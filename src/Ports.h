#pragma once

#include "verible/verilog/CST/type.h"
#include "verible/verilog/CST/port.h"
#include "Dimensions.h"

using namespace verilog;
using namespace verible;

struct Port
{
    std::string name;
    std::string direction;
    std::string portType;
    std::string signedness;
    std::vector<Dimension> packed_dimensions;   // This net's packed dimensions
    std::vector<Dimension> unpacked_dimensions; // This net's unpacked

    static const verible::SyntaxTreeNode *
    GetDataTypeFromPortDeclaration(const Symbol &symbol)
    {
        return verible::GetSubtreeAsNode(
            symbol,
            verilog::NodeEnum::kPortDeclaration,
            2,
            verilog::NodeEnum::kDataType);
    }

    static const verible::SyntaxTreeNode *
    GetTypeFromPortDeclaration(const Symbol &symbol)
    {
        const verible::SyntaxTreeNode *data_type_node =
            GetDataTypeFromPortDeclaration(symbol);
        if (!data_type_node)
            return nullptr;
        return verible::GetSubtreeAsNode(
            *data_type_node,
            verilog::NodeEnum::kDataType,
            1,
            verilog::NodeEnum::kDataTypePrimitive);
    }

    void makePort(const SyntaxTreeNode &port_node)
    {
        const verilog::NodeEnum tag = verilog::NodeEnum(port_node.Tag().tag);
        const SyntaxTreeLeaf *const dir_leaf =
            tag == verilog::NodeEnum::kPortDeclaration
                ? GetDirectionFromPortDeclaration(port_node)
                : GetDirectionFromModulePortDeclaration(port_node);
        const SyntaxTreeLeaf *const id_leaf =
            tag == verilog::NodeEnum::kPortDeclaration
                ? GetIdentifierFromPortDeclaration(port_node)
                : GetIdentifierFromModulePortDeclaration(port_node);
        if (!dir_leaf || !id_leaf)
            return;

        const auto &port_type_symbol = GetTypeFromPortDeclaration(port_node);
        portType = port_type_symbol
                       ? std::string(StringSpanOfSymbol(*port_type_symbol))
                       : "";

        direction = dir_leaf->get().text();
        name = id_leaf->get().text();
        packed_dimensions =
            GetDimensionsFromNodes(FindAllPackedDimensions(port_node));
        unpacked_dimensions =
            GetDimensionsFromNodes(FindAllUnpackedDimensions(port_node));
    }

    static void printPort(std::ostream &os, const Port &port)
    {
        os << port.name;

        if (!port.packed_dimensions.empty())
        {
            for (const Dimension &dimension : port.packed_dimensions)
            {
                os << dimension;
            }
        }

        if (!port.unpacked_dimensions.empty())
        {
            for (const Dimension &dimension : port.unpacked_dimensions)
            {
                os << dimension;
            }
        }
    }

    friend std::ostream &operator<<(std::ostream &os, const Port port)
    {
        os << "Port : " << port.direction << " ";
        printPort(os, port);
        return os;
    }
};
