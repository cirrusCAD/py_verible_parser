#pragma once

#include "verible/verilog/CST/declaration.h"
#include "verible/verilog/CST/identifier.h"
#include "InstancePorts.h"

using namespace verilog;
using namespace verible;

struct Instance
{
    std::string name;
    std::string cell;
    std::list<InstancePort> portConnections;
    std::map<std::string, std::string> parameters;

    friend std::ostream &operator<<(std::ostream &os, const Instance &inst)
    {
        os << "Instance Name: " << inst.name << " Cell: " << inst.cell << "\n";
        return os;
    }

    void makeInstance(const Symbol &instance_node)
    {
        const auto *cellName_node = GetTypeIdentifierFromDataDeclaration(instance_node);

        if (cellName_node == nullptr)
            return;

        const auto *unqualified_id = GetIdentifier(*cellName_node);
        if (unqualified_id == nullptr)
            return;

        cell = unqualified_id->get().text();

        makeInstancePortsAndParams(instance_node);
    }

    void makeInstancePortsAndParams(const Symbol &instance_node)
    {
        for (const auto &instNode : FindAllGateInstances(instance_node))
        {
            const auto *instNameToken = GetModuleInstanceNameTokenInfoFromGateInstance(*instNode.match);

            name = instNameToken->text();

            makeInstancePorts(*instNode.match);
        }

        makeInstanceParams(instance_node);
    }

    void makeInstancePorts(const Symbol &instance_node)
    {
        const auto *parens =
            GetParenGroupFromModuleInstantiation(instance_node);

        const auto &ports = FindAllActualNamedPort(*parens);
        for (const auto &port : ports)
        {
            InstancePort instPort;
            instPort.makeInstancePort(*port.match);
            portConnections.push_back(instPort);
        }
    }

    void makeInstanceParams(const Symbol &instance_node)
    {
        const auto &nameParams =
            SearchSyntaxTree(instance_node, NodekParamByName());

        for (const auto &nameParam : nameParams)
        {
            const auto &paramName =
                GetNamedParamFromActualParam(*nameParam.match);
            const auto &paramValue =
                GetParenGroupFromActualParam(*nameParam.match);

            if (paramName && paramValue)
            {
                const auto &expression = getExpression(*paramValue);
                parameters.insert(std::make_pair(std::string(paramName->get().text()),
                                                 std::string(StringSpanOfSymbol(*expression))));
            }
        }
    }
};