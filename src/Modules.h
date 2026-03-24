#pragma once

#include "verible/verilog/CST/module.h"
#include "Params.h"
#include "Ports.h"
#include "Configurations.h"
#include "Wires.h"
#include "Assigns.h"
#include "Instances.h"

using namespace verilog;
using namespace verible;

struct Module
{
    std::string name;
    std::map<std::string, Param> params;
    std::map<std::string, Port> ports;
    std::map<std::string, Wire> wires;
    std::vector<Assign> assigns;
    std::map<std::string, Instance> instances;
    std::set<std::string> instanceCells;
    std::shared_ptr<Configurations> configs;

    friend std::ostream &operator<<(std::ostream &os, const Module &mod)
    {
        os << "Module Name: " << mod.name << "\n";
        os << "Ports:\n";
        for (const auto &[port_name, port] : mod.ports)
        {
            os << port;
        }
        // os << "\nParameters: ";
        // for (const auto &param : parameters)
        // {
        //     os << param << " ";
        // }
        // os << "\nInstances: ";
        // for (const auto &inst : instances)
        // {
        //     os << inst << " ";
        // }
        os << "\n";
        return os;
    }

    bool operator<(const Module &other) const
    {
        return name < other.name;
    }

    void makeModule(const Symbol &module)
    {
        name = std::string(GetModuleName(module)->get().text());
        makeParams(module);
        makePorts(module);
        makeWires(module);
        makeAssigns(module);
        makeInstances(module);
        makeInstanceCells(module);
    }

    void makeParams(const Symbol &module)
    {
        const auto &param_decl = FindAllParamDeclarations(module);
        for (const auto &param_node : param_decl)
        {
            Param p;
            p.makeParam(*param_node.match);
            params.insert(std::pair(p.name, p));
        }
    }

    void makePorts(const Symbol &module)
    {
        const auto module_ports = GetModulePortDeclarationList(module);
        if (module_ports)
        {
            for (const SymbolPtr &port : module_ports->children())
            {
                if (port->Kind() == SymbolKind::kLeaf)
                    continue;
                const SyntaxTreeNode &port_node = SymbolCastToNode(*port);
                const verilog::NodeEnum tag = verilog::NodeEnum(port_node.Tag().tag);
                if (tag == verilog::NodeEnum::kPortDeclaration)
                {
                    Port p;
                    p.makePort(port_node);
                    ports.insert(std::pair(p.name, p));
                }
            }
        }
        else
        {
            const auto port_decls = FindAllModulePortDeclarations(module);
            for (const auto &port : port_decls)
            {
                Port p;
                p.makePort(SymbolCastToNode(*port.match));
                ports.insert(std::pair(p.name, p));
            }
        }
    }

    void makeWires(const Symbol &module)
    {
        const auto &wire_decls = FindAllNetDeclarations(module);
        for (const auto &wire_node : wire_decls)
        {
            Wire w;
            w.makeWire(*wire_node.match);
            wires.insert(std::pair(w.name, w));
        }
    }

    void makeAssigns(const Symbol &module)
    {
        const auto &assigns_found = SearchSyntaxTree(module, NodekContinuousAssignmentStatement());
        for (const auto &assign : assigns_found)
        {
            Assign a;
            a.makeAssign(*assign.match);
            assigns.push_back(a);
        }
    }

    void makeInstances(const Symbol &module)
    {
        for (const auto &data : FindAllDataDeclarations(module))
        {
            Instance inst;
            inst.makeInstance(*data.match);
            instances.insert(std::pair(inst.name, inst));
        }
    }

    void makeInstanceCells(const Symbol &module)
    {
        for (const auto &data : FindAllDataDeclarations(module))
        {
            const verible::Symbol *const type_id_node = GetTypeIdentifierFromDataDeclaration(*data.match);
            if (!type_id_node)
                continue;
            const std::string_view dependency_name = StringSpanOfSymbol(*type_id_node);
            instanceCells.insert(std::string(dependency_name));
        }
    }

    bool areAllInstancesUndefined(const std::set<std::string> &undefinedCells) const
    {
        for (const auto &cellName : instanceCells)
        {
            if (undefinedCells.count(cellName) == 0)
            {
                return false;
            }
        }
        return true;
    }
};
