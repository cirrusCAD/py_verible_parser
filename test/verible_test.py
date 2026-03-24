import os

import py_verible_parser as verible
import pickle

import unittest
from tempfile import NamedTemporaryFile

testModule = '''
module moduleTest
#(
  parameter int Test = 4,  
  parameter reg BUS_WIDTH [7:0] = 8'b1000,
  parameter DATA_WIDTH=64
)
(
  input A,
  output [2:0] B
);
  wire [3:0] WireTest;
  assign WireTest[3] = A;
  assign A = WireTest[1];
  sub u2( .in(WireTest[2]), .out(B), .fail );
endmodule
'''

testConfig = '''
config my_config;
   design multi_core_tb;
   default liblist lx6lib lx4lib;
   instance multi_core_tb.lx6_inst  use lx6_config:config;
   cell lvl_dyn_1p08_1p32_to_1p5_5p0_nt8v use tr065_crus_custom_ip.lvl_dyn_1p08_1p32_to_1p5_5p0_nt8v;
endconfig
'''

test_implicit_port_connections= '''
module top ();
  sub u1(.*);
endmodule
'''

test_define_ports='''
module definePorts ();
  iir_real 
  #(.ORDER(ORDER_GFM))
  u_iir_real (      
      .clk        (`DAC_SUBSYS(0).clk_pwm),
      .rst_b      (`EXT_IF.I_RESETB_if.probe_logic && `CHIP_IF.probes.rst_sw_an  && `DIGTOP_NO_SWRAP.u_classd_wrapper.pdnb_clk_pwm),          
      .din        (AMP_OUT_DIFF),
      .din_valid  (1'b1),
      .a          ( {iir_den, GFM} ), // from the include file
      .b          (iir_num),  // from the include file
      .gain       (iir_gain),  // from the include file
      .out        (iir_data_out),
      .out_valid  ()      
  );
endmodule
'''

class Verilog_Module(unittest.TestCase):
   
  @classmethod
  def setUpClass(self):
    with NamedTemporaryFile(mode="w+", suffix=".sv", delete=True) as temp_file:
      temp_file.write(testModule)
      temp_file.write('\n')
      temp_file.write(testConfig)
      temp_file.flush()
      self.analyzer = verible.project_verilog_parser( [ temp_file.name ], printTree=False )      

  def test_analyzeModule(self):
    self.assertEqual( len(self.analyzer.modules),1)

    for module in self.analyzer.modules.values():
      self.assertEqual(module.name, 'moduleTest')

      self.assertEqual(len(module.configs), 1)

      self.assertSetEqual(module.configs.defaultLibs(), {'lx4lib', 'lx6lib'})

      self.assertEqual(
        module.configs.findLibraryFromCellName('lvl_dyn_1p08_1p32_to_1p5_5p0_nt8v'),
        'tr065_crus_custom_ip.lvl_dyn_1p08_1p32_to_1p5_5p0_nt8v')
      
      self.assertEqual(module.configs.findLibraryFromCellName('NOT_FOUND'),'')      

      self.assertEqual( len(module.ports) , 2)
      self.assertListEqual( [repr(i) for i in module.ports.values()],  ['Port : input A', 'Port : output B<2:0>'] )

      self.assertEqual( len(module.wires) , 1)   
      self.assertListEqual( [str(i) for i in module.wires.values()], ['WireTest<3:0>'] )

      self.assertEqual( len(module.assigns) , 2)    
      self.assertListEqual( [str(i) for i in module.assigns], ['Assign : WireTest<3> -> A', 'Assign : A -> WireTest<1>'] )

      self.assertEqual( len(module.instances) , 1)     

      for inst in module.instances.values():
        self.assertEqual( inst.cell, 'sub')
        self.assertEqual( inst.name, 'u2')
        
        self.assertEqual( len(inst.portConnections) , 2)   

        portList = [str(i) for i in inst.portConnections]
        expected = ['InstPort : in .( WireTest<2> )', 'InstPort : out .( B )']
        self.assertListEqual( portList, expected)

  def test_does_it_pickle(self):
    file_path = 'test.data'
  
    if os.path.exists(file_path):
      os.remove(file_path)

    try:
      with open(file_path, "wb") as f:
        try:
          pickle.dump(self.analyzer, f, protocol=pickle.HIGHEST_PROTOCOL)
        except Exception as e:
          self.fail(f"Pickling self.analyzer failed: {e}")

      with open(file_path, "rb") as f:
        results = pickle.load(f)

      self.assertIsNotNone(self.analyzer)
      self.assertIsNotNone(results)
    finally:
      if os.path.exists(file_path):
        os.remove(file_path)      

class Verilog_ImplicitPortConnections(unittest.TestCase):
    
    @classmethod
    def setUpClass(self):
      with NamedTemporaryFile(mode="w+", suffix=".sv", delete=True) as temp_file:
        temp_file.write(test_implicit_port_connections)
        temp_file.flush()        
        self.analyzer = verible.project_verilog_parser( [ temp_file.name ], printTree=False )      

    def test_ImplicitPortConnections(self):
      self.assertEqual( len(self.analyzer.modules),1)

      for module in self.analyzer.modules.values():
        self.assertEqual(module.name, 'top')

        self.assertEqual( len(module.instances) , 1)     

        for inst in module.instances.values():
          self.assertEqual( inst.cell, 'sub')
          self.assertEqual( inst.name, 'u1')
          
          self.assertEqual( len(inst.portConnections) , 1)   

          portList = [str(i) for i in inst.portConnections]
          expected = [ 'InstPort : .* .(  )' ]
          self.assertListEqual( portList, expected)   

class Verilog_DefinePorts(unittest.TestCase):
    @classmethod
    def setUpClass(self):
      with NamedTemporaryFile(mode="w+", suffix=".sv", delete=True) as temp_file:
        temp_file.write(test_define_ports)
        temp_file.flush()        
        self.analyzer = verible.project_verilog_parser( [ temp_file.name ], printTree=False )  
        

    def test_ImplicitPortConnections(self):
      self.assertEqual( len(self.analyzer.modules),1)

      for module in self.analyzer.modules.values():
        self.assertEqual(module.name, 'definePorts')

        self.assertEqual( len(module.instances) , 1)     

        for inst in module.instances.values():
          self.assertEqual( inst.cell, 'iir_real')
          self.assertEqual( inst.name, 'u_iir_real')

          self.assertIn('ORDER', inst.parameters)
          self.assertEqual(inst.parameters['ORDER'], 'ORDER_GFM')

          self.assertEqual( len(inst.portConnections) , 9)   


class Verilog_Config(unittest.TestCase):
   
  @classmethod
  def setUpClass(self):
    with NamedTemporaryFile(mode="w+", suffix=".sv", delete=True) as temp_file:
      temp_file.write(testConfig)
      temp_file.flush()
      self.analyzer = verible.project_verilog_parser( [ temp_file.name ], printTree=False )      

  def test_ConfigLenth(self):
     self.assertEqual( len(self.analyzer.configurations), 1)
   
  def test_doesItPickle(self):
    file = 'test.data'
  
    if os.path.exists(file):
      os.remove(file)

    with open(file, "wb") as f:
      pickle.dump(self.analyzer, f, protocol=pickle.HIGHEST_PROTOCOL)

    with open(file, "rb") as f:
      results = pickle.load(f)

    if os.path.exists(file):
      os.remove(file)  

    self.assertIsNotNone(self.analyzer)
    self.assertIsNotNone(results)

  def test_Config(self):
    self.assertEqual( len(self.analyzer.configurations), 1)

    for config in self.analyzer.configurations:
      self.assertEqual(config.configName, 'my_config')
      self.assertEqual(config.designName, 'multi_core_tb')
      self.assertEqual( len(config.rules), 2 )
      self.assertEqual( len(config), 2 )
      self.assertListEqual( config.defaultLib, ['lx6lib', 'lx4lib'] )
      self.assertListEqual( list(config.rules), ['lvl_dyn_1p08_1p32_to_1p5_5p0_nt8v', 'multi_core_tb.lx6_inst'] )
      self.assertListEqual( [rule.value for rule in config], ['tr065_crus_custom_ip.lvl_dyn_1p08_1p32_to_1p5_5p0_nt8v', 'lx6_config:config'] )


if __name__ == '__main__':
  unittest.main()
