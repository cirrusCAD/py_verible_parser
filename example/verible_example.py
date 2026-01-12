from py_verible_parser import project_verilog_parser
from tempfile import NamedTemporaryFile

exampleModule = '''
module exampleModule 	
#(
    parameter reg BUS_WIDTH [7:0] = 8'b1000,
    parameter int DATA_WIDTH=64,
    parameter DATA_DATA=8
)
(
    input logic a,
    input wire b,
    output reg z
);

// wire [BUS_WIDTH-1:0] sub;
wire a1, b2, z2;
assign sub[0] = a;
assign sub[1] = b;

add_x4 I0 (.a(a), .b(b), .z(z));
add_x2 I1 (.a(sub[0]), .b(sub[1]), .z(sub[2]));
add_x2 I2 (.a(a1), .b(b2), .z(z2));

endmodule

module example2 (
    input Port1,
    input Port2,
    output Port3
);

endmodule

config my_config;
   design my_design;
   default liblist defaultLibraryName1 defaultLibraryName2;
   cell add_x2 use customLibrary.add_x2;
endconfig

'''

with NamedTemporaryFile(mode="w+", suffix=".sv", delete=True) as temp_file:
    temp_file.write(exampleModule)
    temp_file.flush()

    # Reads & Parsers all System Verilog files
    try:
        analyzer = project_verilog_parser([ temp_file.name ], printTree=True)
    except Exception as e:
        # Catch any parsing errors
        print(f"Error - {e}")
        exit(1)

    print('+' * 20)

    print('Design Summary Information :')

    #Top Modules
    topModuleList = analyzer.topModule()
    print(f'Top Module : {", ".join(sorted([str(i.name) for i in topModuleList]))}')

    # Total Modules Parsed
    print(f'Total Modules Parsed : {len(analyzer.modules)}')

    # Total Configs Parsed
    print(f'Total Configs Parsed : {len(analyzer.configs)}')

    # Modules Instances without module definitions
    print(f'Undefined Modules : {", ".join([i for i in analyzer.undefinedCells()])}')

    # Modules that contain only undefined instances
    undefinedInstanceCells = analyzer.undefinedInstanceCells()
    print(f'Cells with only undefined Instances : {", ".join(sorted([str(i.name) for i in undefinedInstanceCells]))}')

    # # build Order
    # buildOrder = analyzer.buildOrder()
    # for topModuleStr, orderDict in buildOrder.items():
    #     print(f'Build Order for Top Module : {topModuleStr}')
    #     for orderIndex, moduleList in orderDict.items():
    #         print(f'\tOrder {orderIndex} : {", ".join([str(i.name) for i in moduleList])}')

    print('+' * 20 + '\n')

    # Print All Parsed Modules 
    for moduleName, module in analyzer.modules.items():
        print('!='*20)
        print(f"Module : {module.name}")

        for paramName, param in module.params.items():
            print(f'\t{repr(param)}')
        
        # Print Module Port Information
        for portName, port in module.ports.items():
            print( f'\t{repr(port)}' )
        
        # Print Module Wire Information
        for wireName, wire in module.wires.items():
            print(f'\t{repr(wire)}')

        # Print Module Wire Information
        for assign in module.assigns:
            print(f'\t{repr(assign)}')

        # Print Module Instance Information
        for instName, inst in module.instances.items():
            print(f'\t{repr(inst)}')

            # Find Library Inst from Cell Name
            lib = module.configs.findLibraryFromCellName(inst.cell)
            if lib:
                print(f'\t\tLibrary : {lib}')

            # Print Instance Port Information
            for instPort in inst.portConnections:
                print(f"\t\t{repr(instPort)}")
        
        # Print All Instanace Cell used in the Module
        print(f'\tInstance Cells : {", ".join(sorted(module.instanceCells))}')		
        print('!='*20 + '\n')		


    print('+' * 20)

    # Set of all configs default libs
    defaultLibs = analyzer.configs.defaultLibs()
    print(f'Default Library = {defaultLibs}')

    # Find Library to use by Cell Name
    # Returns empty string if library is not found
    cell = 'add_x2'
    found = analyzer.configs.findLibraryFromCellName(cell)
    print(f'Found Library {cell} -> ({found})')

    cell = 'add_x4'
    found = analyzer.configs.findLibraryFromCellName(cell)
    print(f'Found Library {cell} -> ({found})')    

    # Print All Parsed Configs
    for config in analyzer.configs:

        print('-' * 20)

        # Print Config     
        print(f'{config}')

        # Print Default Libraries
        print(f'\tDefault Lib : {config.defaultLib}')

        # Print All Rules for Config 
        for rule in config:
            print(f'\t{rule}')

        print('-' * 20)

    print('+' * 20) 

print('Example Complete')
