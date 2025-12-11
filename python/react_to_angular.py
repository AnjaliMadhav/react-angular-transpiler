import re
import os

# Configuration (generalized for any React file)
react_file = 'react/TodoList.jsx'  # Update to your React file path
angular_dir = 'angular_output'
os.makedirs(angular_dir, exist_ok=True)

# Read the React code
try:
    with open(react_file, 'r', encoding='utf-8') as f:
        react_code = f.read()
except FileNotFoundError:
    raise FileNotFoundError(f"React file '{react_file}' not found. Please ensure the file exists.")

# Step 1: Extract component name dynamically (supports function or const declarations)
component_match = re.search(r'(?:function|const)\s+(\w+)\s*=\s*\(?\s*function\s*\(?\s*', react_code) or re.search(r'function\s+(\w+)\s*\(', react_code)
if not component_match:
    raise ValueError("Could not find component name. Ensure it's declared as 'function Component()' or 'const Component = () =>'")
component_name = component_match.group(1)
selector = f'app-{component_name.lower()}'

# Update file names based on component
angular_ts_file = os.path.join(angular_dir, f'{component_name}.component.ts')
angular_html_file = os.path.join(angular_dir, f'{component_name}.component.html')

# Step 2: Extract useState declarations (general)
state_lines = re.findall(
    r'const\s+\[(\w+),\s*set([A-Z][a-zA-Z]*)?\]?\s*=\s*useState\s*\(\s*(.*?)\s*\)\s*;',  # Flexible setter capture
    react_code
)
state_vars = {}
setter_map = {}  # Map setter prefix (lowered) to var for accurate casing
for var, setter_prefix, initial_value in state_lines:
    # Clean initial value
    initial_value = initial_value.strip()
    # Remove outer quotes if string
    if (initial_value.startswith("'") or initial_value.startswith('"')) and (initial_value.endswith("'") or initial_value.endswith('"')):
        initial_value = initial_value[1:-1]
    # Escape for TS if needed
    if not initial_value.startswith('['):
        initial_value = f"'{initial_value}'" if initial_value else "''"
    state_vars[var] = initial_value
    if setter_prefix:
        setter_map[setter_prefix.lower()] = var  # e.g., 'newtodo': 'newTodo'

# Step 3: Extract functions (general arrow functions)
functions = re.findall(r'const\s+(\w+)\s*=\s*\(?(.*?)?\)?\s*=>\s*{(.*?)}', react_code, re.DOTALL)
func_dict = {}
for name, params, body in functions:
    if not params: params = ''  # Default no params
    # First, replace bare var references to this.var
    for state_var in state_vars:
        body = re.sub(rf'\b{state_var}\b(?!\.)', f'this.{state_var}', body)
    # Then, transform setState: setVar(expr) -> this.var = expr (using setter_map for casing)
    def replace_setter(m):
        prefix = m.group(1).lower()
        var_name = setter_map.get(prefix, prefix)  # Fallback to lowered prefix
        return f"this.{var_name} = {m.group(2)}"
    body = re.sub(r'set([A-Z][a-zA-Z]*)\(\s*(.*?)\s*\)', replace_setter, body)
    # Handle common ops like trim()
    body = re.sub(r'(\w+)\.trim\s*\(\s*\)', r'this.\1.trim()', body)
    # Clean up semicolons before braces
    body = re.sub(r';\s*}', '}', body)
    body = body.strip()
    # Conditional brace append for if blocks only (count open vs close)
    open_braces = body.count('{')
    close_braces = body.count('}')
    if open_braces > close_braces and 'if (' in body:
        body += '\n    }'  # Close if block
    func_dict[name] = {'params': params.strip(), 'body': body.strip()}

# Step 4: Extract the return JSX block (general, with fallback)
jsx_block_match = re.search(r'return\s*\(\s*(<[\w/][^>]*>[\s\S]*?</[\w/][^>]*>)\s*\)\s*;', react_code, re.DOTALL)
if not jsx_block_match:
    jsx_block_match = re.search(r'return\s*\(\s*([\s\S]*?)\s*\)\s*;', react_code, re.DOTALL)
if not jsx_block_match:
    raise ValueError("Could not extract JSX block from return statement")
jsx = jsx_block_match.group(1).strip()

# Step 5: Convert JSX to Angular template (generalized, reordered for accuracy)
template = jsx

# 5.1 Specialized replacements BEFORE interpolation (to avoid brace conflicts)
# Replace map to *ngFor (multiline, adds *ngFor to inner <li>)
map_pattern = r'\{(\w+)\.map\s*\(\s*\(\s*(\w+),\s*\w+\s*\)\s*=>\s*\(\s*([\s\S]*?)\s*\)\s*\)\s*\}'
map_match = re.search(map_pattern, template, re.DOTALL | re.IGNORECASE)
if map_match:
    array_var = map_match.group(1)
    item_var = map_match.group(2)
    inner_html = map_match.group(3).strip()
    # Add *ngFor to the inner <li> tag
    inner_html = re.sub(r'<li', f'<li *ngFor="let {item_var} of {array_var}"', inner_html, flags=re.IGNORECASE)
    # Clean key
    inner_html = re.sub(r'key=\{[^}]+\}', '', inner_html, flags=re.IGNORECASE)
    # Prepare for interpolation (replace {item_var} with {{item_var}})
    inner_html = inner_html.replace(f'{{{item_var}}}', f'{{ {item_var} }}')
    template = template.replace(map_match.group(0), inner_html)

# Replace controlled input (include closing tag)
template = re.sub(
    r'<input\s+type="text"\s+value=\{(\w+)\}\s+onChange=\{[^}]+\}\s*/>',
    r'<input type="text" [(ngModel)]="\1" />',
    template,
    flags=re.DOTALL
)

# Replace button event
template = re.sub(r'onClick=\{(\w+)\}', r'(click)="\1()"', template)

# Remove keys if any remaining
template = re.sub(r'key=\{[^}]+\}', '', template)

# 5.2 General interpolation AFTER specialized replacements: {expr} -> {{expr}}
template = re.sub(r'\{([^}]+)\}', r'{{ \1 }}', template)

# 5.3 General: className -> class
template = re.sub(r'className\s*=\s*"{([^"]*)}"', r'class="\1"', template)

# 5.4 General events fallback (if any remain)
event_map = {'Click': 'click', 'Change': 'input', 'Submit': 'submit', 'KeyDown': 'keydown'}  # Extend as needed
for react_event, angular_event in event_map.items():
    pattern = rf'on{react_event}\s*=\s*{{(\w+)}}'
    replacement = f'({angular_event})="\1()"'
    template = re.sub(pattern, replacement, template)

# 5.5 Basic conditional placeholder
template = re.sub(r'\{([^?]+)\?([^:]+):[^}]+\}', r'<span *ngIf="\1">\2</span>', template)

# 5.6 Formatting: Add indentation and clean
template = re.sub(r'>\s*<', '>\n  <', template)
template = re.sub(r'\s+/>', ' />', template)
template = re.sub(r'', '', template)  # Remove garbled characters
if not template.startswith('<div>'):
    template = f'<div>\n  {template}\n</div>'

# Step 6: Build Angular TypeScript class (complete standalone with FormsModule)
ts_content = f"""import {{ Component }} from '@angular/core';
import {{ FormsModule }} from '@angular/forms';

@Component({{
  selector: '{selector}',
  standalone: true,
  imports: [FormsModule],
  templateUrl: './{os.path.basename(angular_html_file)}',
  styleUrls: ['./{component_name}.component.css']
}})
export class {component_name}Component {{
  // Converted states
"""

for var, init in state_vars.items():
    type_hint = 'string[]' if init.startswith('[') else 'string'
    ts_content += f"  {var}: {type_hint} = {init};\n"

for name, info in func_dict.items():
    params = info['params'] if info['params'] else ''
    ts_content += f"\n  {name}({params}) {{\n    {info['body']}\n  }}\n"

ts_content += "}\n"  # Class closure

# Step 7: Write files
with open(angular_ts_file, 'w', encoding='utf-8') as f:
    f.write(ts_content)
with open(angular_html_file, 'w', encoding='utf-8') as f:
    f.write(template)

print(f"General conversion complete for '{component_name}'!")
print(f"Generated:")
print(f"  • {angular_ts_file}")
print(f"  • {angular_html_file}")
print("\nNotes:")
print("- Extend event_map for more events.")
print("- For complex JSX, consider a JS parser like esprima.")
print("- Test with your React file at '{react_file}'.")