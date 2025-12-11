# React to Angular Transpiler

## Objective

To build a Python script that converts a React functional component into an Angular component by extracting JSX and generating Angular-compatible HTML and TypeScript files.

## My Approach

First, I analyzed the differences between React and Angular. React uses JSX and hooks in a single file, while Angular uses separate TypeScript and HTML files with directives. Some key differences I identified:

- React uses `{expression}` for data binding, Angular uses `{{ expression }}`
- React uses `onClick={handler}`, Angular uses `(click)="handler()"`
- React uses `.map()` for lists, Angular uses `*ngFor`
- React uses `useState` for state, Angular uses class properties

 researched methods to convert React to Angular. I compared AST-based parsing and regex-based transformation, and chose regex for its simplicity and no external dependencies.

studied the sample React code to understand how `useState` works, how functions update state, and how JSX renders the UI. I also studied Angular structure to find equivalent patterns.and identified the work flow

The transpiler works in stages:

```
React Source (.jsx) → Regex Parser → Transformation → Code Generator → Angular Output (.ts + .html)
```

The script reads the React file and uses regular expressions to extract the component name, state variables, functions, and JSX. It then converts React patterns to Angular equivalents and generates the output files.

## Implementation

1. **Extract Component Name** - Find the function name from `function TodoList()` and use it for Angular component naming.

2. **Extract State Variables** - Find `useState` declarations and convert them to Angular class properties.
   - `const [todos, setTodos] = useState([])` → `todos: string[] = []`

3. **Transform Functions** - Convert React state setters to Angular property assignments.
   - `setTodos([...todos, newTodo])` → `this.todos = [...this.todos, this.newTodo]`

4. **Convert JSX to Angular Template** - Apply transformations in order:
   - `.map()` loops → `*ngFor` directive
   - `onClick={handler}` → `(click)="handler()"`
   - `value` + `onChange` → `[(ngModel)]`
   - `{expression}` → `{{ expression }}`
   - `className` → `class`

5. **Generate Output Files** - Create the Angular component TypeScript file with class properties and methods, and the HTML template file with converted markup.

## Technologies Used

- Python 3
- Regular Expressions
- File I/O (Python standard library)

