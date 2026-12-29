# ANSYS Fluent Built-in UDF Compiler Workflow

Compile ANSYS Fluent `.c` UDFs using **Fluent 2022 R2's built-in `clang-cl` compiler** — **no Visual Studio installation required**.

## Option 1: Batch File (`compile_udf.bat`)
1. **Drag & Drop:** Drag any `.c` file directly onto `compile_udf.bat`.
2. **Double-Click:** Run `compile_udf.bat` and enter the `.c` file path and solver version (`2ddp`, `3ddp`, `2d`, `3d`).
3. **Command Line:**
   ```cmd
   compile_udf.bat "C:\path\to\my_udf.c" 2ddp libudf
   ```

## Option 2: Python Script (`compile_udf.py`)
Uses Python standard library only (no extra packages needed).

- **Basic:**
  ```cmd
  python compile_udf.py "C:\path\to\my_udf.c"
  ```
- **Multiple sources / headers / 3D double precision / clean rebuild:**
  ```cmd
  python compile_udf.py udf1.c udf2.c --headers my_header.h --arch 3ddp --lib myudf --clean
  ```
- **Interactive mode:**
  ```cmd
  python compile_udf.py --interactive
  ```

## Output
The compiled library is placed in `<work_dir>\<lib_name>\win64\<arch>_host\libudf.dll` and `<arch>_node\libudf.dll`, ready to load in Fluent via **User-Defined → Functions → Manage… → Load**.

> **Note:** Harmless `cl.exe` / `nmake` warnings in the Fluent log can be ignored — Fluent falls back automatically to its bundled `clang-cl` and `lld-link` compiler.
