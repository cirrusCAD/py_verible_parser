#include <pybind11/pybind11.h>
#include <pybind11/stl.h>

#include <fstream>
#include <memory>
#include <numeric>

#include "Parser.h"

namespace py = pybind11;

PYBIND11_MODULE(py_verible_parser, m)
{

  py::class_<Rule>(m, "Rule")
      .def_readonly("name", &Rule::name)
      .def_readonly("value", &Rule::value)
      .def("__repr__", [](const Rule &rule)
           {
            std::stringstream stream;
            stream << rule;
            return stream.str(); })
      .def(
          py::pickle([](const Rule &p)
                     { return py::make_tuple(p.name, p.value); }, [](py::tuple t)
                     {
          if (t.size() != 2)
            throw std::runtime_error("Invalid pickle state for Rule");
          return Rule{t[0].cast<std::string>(),
                            t[1].cast<std::string>()}; }));

  py::class_<Configuration>(m, "Configuration")
      .def_readonly("configName", &Configuration::configName)
      .def_readonly("designName", &Configuration::designName)
      .def_readonly("defaultLib", &Configuration::defaultLib)
      .def_readonly("rules", &Configuration::rules)
      .def("__len__", [](const Configuration &config)
           { return config.rules.size(); })
      .def("__iter__", [](const Configuration &config)
           { return py::make_value_iterator(config.rules.begin(), config.rules.end()); }, py::keep_alive<0, 1>()) // Keep the SimpleConfig alive while iterating
      .def("__repr__", [](const Configuration &config)
           {
            std::stringstream stream;
            stream << config;
            return stream.str(); })
      .def(py::pickle([](const Configuration &p)
                      { return py::make_tuple(p.configName, p.designName, p.defaultLib, p.rules); }, [](py::tuple t)
                      {
                if (t.size() != 4)
                  throw std::runtime_error("Invalid pickle state for Configuration");
                Configuration cfgs;
                cfgs.configName = t[0].cast<std::string>();
                cfgs.designName = t[1].cast<std::string>();
                cfgs.defaultLib = t[2].cast<std::list<std::string>>();
                cfgs.rules = t[3].cast<std::map<std::string, Rule>>();
                return cfgs; }));

  py::class_<Configurations>(m, "Configurations")
      .def_readonly("configs", &Configurations::configs)
      .def("defaultLibs", &Configurations::defaultLibs,
           "Returns a set of default libraries used in the module")
      .def("findLibraryFromCellName", &Configurations::findLibraryFromCellName,
           "Finds the library associated with a given cell name")
      .def("__len__", [](const Configurations &self)
           { return self.configs.size(); }, "Returns the number of Configuration objects in this Configurations")
      .def("__iter__", [](const Configurations &self)
           { return py::make_value_iterator(self.configs.begin(),
                                            self.configs.end()); })
      .def("__getitem__", [](const Configurations &self, const std::string &key)
           {
            auto it = self.configs.find(key);
            if (it == self.configs.end())
              throw py::key_error("Key not found: " + key);
            return it->second; }, py::return_value_policy::reference_internal, "Get a Configuration by its name")
      .def("__contains__", [](const Configurations &self, const std::string &key)
           { return self.configs.find(key) != self.configs.end(); }, "Check if a Configuration exists by its name")
      .def(py::pickle([](const Configurations &self)
                      { return py::make_tuple(self.configs); }, [](py::tuple t)
                      {
          if (t.size() != 1)
            throw std::runtime_error("Invalid pickle state for Configurations");
          Configurations cfgs;
          cfgs.configs = t[0].cast<std::map<std::string, Configuration>>();
          return cfgs; }));

  py::class_<DimensionRange>(m, "DimensionRange")
      .def(py::init<int64_t, int64_t>(), py::arg("msb") = 0, py::arg("lsb") = 0)
      .def_readwrite("msb", &DimensionRange::msb)
      .def_readwrite("lsb", &DimensionRange::lsb)
      .def(py::pickle(
          [](const DimensionRange &d)
          {
            // __getstate__: return tuple
            return py::make_tuple(d.msb, d.lsb);
          },
          [](py::tuple t)
          {
            // __setstate__
            if (t.size() != 2)
              throw std::runtime_error(
                  "Invalid pickle state for DimensionRange");
            return DimensionRange{t[0].cast<int64_t>(), t[1].cast<int64_t>()};
          }));

  py::class_<InstancePort>(m, "InstancePort")
      .def_readonly("name", &InstancePort::portName)
      .def_readonly("connection", &InstancePort::connections)
      .def("__repr__",
           [](const InstancePort &instPort)
           {
             std::stringstream stream;
             stream << instPort;
             return stream.str();
           })
      .def("__str__",
           [](const InstancePort &instPort)
           {
             std::stringstream stream;
             stream << instPort;
             return stream.str();
           })
      .def(py::pickle(
          [](const InstancePort &p)
          {
            // __getstate__: serialize as a tuple
            return py::make_tuple(p.portName, p.connections);
          },
          [](py::tuple t)
          {
            if (t.size() != 2)
              throw std::runtime_error(
                  "Invalid pickle state for InstancePort");
            return InstancePort{
                t[0].cast<std::string>(),
                t[1].cast<std::list<std::string>>()};
          }));

  py::class_<Instance>(m, "Instance")
      .def_readonly("name", &Instance::name)
      .def_readonly("cell", &Instance::cell)
      .def_readonly("parameters", &Instance::parameters)
      .def_readonly("portConnections", &Instance::portConnections)
      .def("__repr__",
           [](const Instance &inst)
           {
             std::stringstream stream;
             stream << inst;
             return stream.str();
           })
      .def("__str__",
           [](const Instance &inst)
           {
             std::stringstream stream;
             stream << inst;
             return stream.str();
           })
      .def(py::pickle(
          [](const Instance &inst)
          {
            // __getstate__ (as a tuple)
            return py::make_tuple(inst.name, inst.cell, inst.portConnections, inst.parameters);
          },
          [](py::tuple t)
          {
            if (t.size() != 4)
              throw std::runtime_error("Invalid pickle state for Instance");
            return Instance{t[0].cast<std::string>(),
                            t[1].cast<std::string>(),
                            t[2].cast<std::list<InstancePort>>(),
                            t[3].cast<std::map<std::string, std::string>>()};
          }));

  py::class_<Assign>(m, "Assign")
      .def_readonly("lhs", &Assign::lhs)
      .def_readonly("rhs", &Assign::rhs)
      .def("__repr__",
           [](const Assign &assign)
           {
             std::stringstream stream;
             stream << assign;
             return stream.str();
           })
      .def("__str__",
           [](const Assign &assign)
           {
             std::stringstream stream;
             stream << assign;
             return stream.str();
           })
      .def(py::pickle(
          [](const Assign &s)
          {
            // __getstate__: return a tuple
            return py::make_tuple(s.lhs, s.rhs);
          },
          [](py::tuple t)
          {
            if (t.size() != 2)
              throw std::runtime_error("Invalid pickle state for Assign");
            return Assign{t[0].cast<std::string>(),
                          t[1].cast<std::list<std::string>>()};
          }));

  py::class_<Wire>(m, "Wire")
      .def_readonly("name", &Wire::name)
      // .def_readonly("type", &Wire::type)
      .def_readonly("packed_dimensions", &Wire::packed_dimensions)
      .def_readonly("unpacked_dimensions", &Wire::unpacked_dimensions)
      .def("__repr__", [](const Wire &wire)
           {
          std::stringstream stream;
          stream << wire;
          return stream.str(); })
      .def(py::pickle(
          [](const Wire &p)
          {
            return py::make_tuple(p.name,
                                  // p.type,
                                  p.packed_dimensions, p.unpacked_dimensions);
          },
          [](py::tuple t)
          {
            if (t.size() != 3)
              throw std::runtime_error("Invalid pickle state for Wire");
            Wire wire;
            wire.name = t[0].cast<std::string>();
            // wire.type = t[1].cast<std::string>();
            wire.packed_dimensions = t[1].cast<std::vector<Dimension>>();
            wire.unpacked_dimensions = t[2].cast<std::vector<Dimension>>();
            return wire;
          }));

  py::class_<Param>(m, "Param")
      .def_readonly("name", &Param::name)
      .def_readonly("data_type", &Param::data_type)
      .def_readonly("default_value", &Param::default_value)
      .def_readonly("scope", &Param::scope)
      .def_readonly("signedness", &Param::signedness)
      .def_readonly("packed_dimensions", &Param::packed_dimensions)
      .def_readonly("unpacked_dimensions", &Param::unpacked_dimensions)
      .def("__repr__", [](const Param &param)
           {
            std::stringstream stream;
            stream << param;
            return stream.str(); })
      .def(
          py::pickle(
              [](const Param &p)
              {
                return py::make_tuple(p.name, p.data_type, p.scope, p.signedness, p.default_value, p.packed_dimensions, p.unpacked_dimensions);
              },
              [](py::tuple t)
              {
                if (t.size() != 7)
                  throw std::runtime_error("Invalid pickle state for Param");
                Param param;
                param.name = t[0].cast<std::string>();
                param.data_type = t[1].cast<std::string>();
                param.default_value = t[2].cast<std::string>();
                param.scope = t[3].cast<std::string>();
                param.signedness = t[4].cast<std::string>();
                param.packed_dimensions = t[5].cast<std::vector<Dimension>>();
                param.unpacked_dimensions = t[6].cast<std::vector<Dimension>>();
                return param;
              }));

  py::class_<Port>(m, "Port")
      .def_readonly("name", &Port::name)
      .def_readonly("direction", &Port::direction)
      .def_readonly("portType", &Port::portType)
      .def_readonly("packed_dimensions", &Port::packed_dimensions)
      .def_readonly("unpacked_dimensions", &Port::unpacked_dimensions)
      .def("__repr__",
           [](const Port &port)
           {
             std::stringstream stream;
             stream << port;
             return stream.str();
           })
      .def("__str__",
           [](const Port &port)
           {
             std::stringstream stream;
             port.printPort(stream, port);
             return stream.str();
           })
      .def(
          py::pickle(
              [](const Port &p)
              {
                return py::make_tuple(p.name, p.direction, p.portType, p.packed_dimensions, p.unpacked_dimensions);
              },
              [](py::tuple t)
              {
                if (t.size() != 5)
                  throw std::runtime_error("Invalid pickle state for Port");
                Port port;
                port.name = t[0].cast<std::string>();
                port.direction = t[1].cast<std::string>();
                port.portType = t[2].cast<std::string>();
                port.packed_dimensions = t[3].cast<std::vector<Dimension>>();
                port.unpacked_dimensions = t[4].cast<std::vector<Dimension>>();
                return port;
              }));

  py::class_<Module>(m, "Module")
      .def_readonly("name", &Module::name)
      .def_readonly("params", &Module::params)
      .def_readonly("ports", &Module::ports)
      .def_readonly("wires", &Module::wires)
      .def_readonly("assigns", &Module::assigns)
      .def_readonly("instances", &Module::instances)
      .def_readonly("instanceCells", &Module::instanceCells)
      .def_property_readonly("configs", [](const Module &self) -> Configurations *
                             { return self.configs ? self.configs.get() : nullptr; })
      .def("__repr__",
           [](const Module &mod)
           {
             std::stringstream stream;
             stream << "Module Name: " << mod.name << "\n";
             return stream.str();
           })
      .def(py::pickle(
          [](const Module &mod)
          {
            return py::make_tuple(
                mod.name, mod.params, mod.ports,
                mod.wires, mod.assigns, mod.instances,
                mod.instanceCells,
                mod.configs ? py::cast(*mod.configs) : py::none());
          },
          [](py::tuple t)
          {
            if (t.size() != 8)
              throw std::runtime_error("Invalid pickle state for Module");

            std::shared_ptr<Configurations> configsPtr;
            if (!t[7].is_none())
            {
              configsPtr = std::make_shared<Configurations>(t[7].cast<Configurations>());
            }

            Module mod;
            mod.name = t[0].cast<std::string>();
            mod.params = t[1].cast<std::map<std::string, Param>>();
            mod.ports = t[2].cast<std::map<std::string, Port>>();
            mod.wires = t[3].cast<std::map<std::string, Wire>>();
            mod.assigns = t[4].cast<std::vector<Assign>>();
            mod.instances = t[5].cast<std::map<std::string, Instance>>();
            mod.instanceCells = t[6].cast<std::set<std::string>>();
            return mod;
          }));

  py::class_<SysVerilog>(m, "SysVerilog")
      .def_readonly("modules", &SysVerilog::modules)
      .def_readonly("configurations", &SysVerilog::configurations)
      .def("topModule", &SysVerilog::topModule)
      .def("undefinedCells", &SysVerilog::undefinedCells)
      .def("undefinedInstanceCells", &SysVerilog::undefinedInstanceCells)
      .def("buildOrder", &SysVerilog::buildOrder)
      .def("__repr__", [](const SysVerilog &sv)
           {
            std::stringstream stream;
            stream << "SysVerilog with " << sv.modules.size() << " modules and "
                   << sv.configurations.configs.size() << " configurations.";
            return stream.str(); })
      .def("__getitem__", [](const SysVerilog &self, const std::string &key) -> py::object
           {
            auto module_it = self.modules.find(key);
            if (module_it != self.modules.end())
              return py::cast(module_it->second);
            
            auto config_it = self.configurations.configs.find(key);
            if (config_it != self.configurations.configs.end())
              return py::cast(config_it->second);
            
            throw py::key_error("Key not found: " + key); }, "Get a Module or Configuration by its name")
      .def(py::pickle([](const SysVerilog &mod)
                      { return py::make_tuple(mod.modules, mod.configurations); }, [](py::tuple t)
                      {
          if (t.size() != 2)
            throw std::runtime_error("Invalid pickle state for SysVerilog");

          return SysVerilog{
            t[0].cast<std::map<std::string, Module>>(),
            t[1].cast<Configurations>()
          }; }));

  m.def("project_verilog_parser", &parse_verilog_files,
        py::return_value_policy::take_ownership,
        py::arg("filepaths"),
        py::arg("printTree") = false,
        "A Function to parse a list of System Verilog files");

  m.doc() = "A module for parsing System Verilog files using Verible";
};
