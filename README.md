**Verible Python Code System Verilog Module**
=========================================================

 
### Overview
------------
 
#### Enhancing Verible Performance
 
This Python module accelerates Verible by streamlining the process:
* Bypassing JSON generation
* Skipping Python tree building
* Minimizing additional Python scripting
* Leveraging C to directly generate necessary Python objects, significantly boosting speed.
 
### Building the Python Code
---------------------------
 
#### Environment Setup

* **Source** `setup.sh` Script
    + Sets up the GCC version and exports Environment Variables. 
 
* **Build Tool:** [Bazel](https://bazel.build/)
* **Recommended IDE:** [VSCode](https://code.visualstudio.com/) (with Bazel extension)
 
#### Building with VSCode

1. **Trigger Build:**
    + Press `CTRL + SHIFT + B`
    + Select **"Bazel Build Debug"**
2. **Output:**
    + Successful build generates `py_verible_parser.so` file in the `bazel-bin/` directory.
 
#### Command Line Building

 
```bash
BAZEL_LINKOPTS="-static-libstdc++:-lm" BAZEL_LINKLIBS="-l%:libstdc++.a" bazel-8.2.1-linux-x86_64 build --enable_bzlmod -c dbg --check_visibility=false //:py_verible_parser
```

## Debugging C Code


### Step-by-Step Debugging

1. Set Breakpoints:
    + Open C code files in VSCode
    + Set breakpoints as needed
2. Debug Execution:
    + Run "Debug Bazel Binary" from VSCode's Run menu

## Running Python Code

### Prerequisites


Python Version: 3.11 (configured in MODULE.bazel build file)
Verible Version: 0.0.3933 (configured in MODULE.bazel build file)


## Example Python Code


```python
from py_verible_parser import project_verilog_parser

# Reads & Parsers all System Verilog files
analyzer = project_verilog_parser([ 'testFile_1.sv', 'testFile_2.sv' ])

print('+' * 20)

print(f'Top Modules : {analyzer.topModule}')

# Instances without a Module 
print(f'Undefined Modules : {analyzer.undefinedCells}')



# Print All Parsed Modules 
for moduleName, module in analyzer.modules.items():
    print('!='*20)
    print(f"Module : {module.name} <{module.__class__.__name__}>")
    
    # Print Module Parameter Information
    for paramName, param in module.params.items():
        print(f'\tParameter : {param}')

    # Print Module Port Information
    for portName, port in module.ports.items():
        print( f'\t{repr(port)} - {port}' )

    # Print Module Wire Information
    for wireName, wire in module.wires.items():
        print(f'\t{wire}')

    # Print Module Wire Information
    for assign in module.assigns:
        print(f'\t{assign}')

    # Print Module Instance Information
    for instName, inst in module.instances.items():
        print(f'\t{inst}')	
        # Print Instance Port Information
        for instPort in inst.portConnections:
            print(f"\t\t{instPort}")	
    
    # Print All Instanace Cell used in the Module
    print(f'\tInstance Cells : {", ".join(sorted(module.instanceCells))}')		
    print('!='*20)		

print('+' * 20)


# Set of all configs default libs
defaultLibs = analyzer.defaultLibs()

# Find Library to use by Cell Name
# Returns empty string if library is not found
found = analyzer.findLibraryFromCellName(cell)

# Print All Parsed Configs
for configName, config in analyzer.configs.items():

    print('-' * 20)

    # Print Config     
    print(f'{config}')

    # Print Default Libraries
    print(f'\tDefault Lib : {config.defaultLib}')

    # Print All Rules for Config 
    for name, rule in config.rules.items():
        print(f'\t{rule}')

    print('-' * 20)

print('+' * 20) 

```
