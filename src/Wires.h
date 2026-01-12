#pragma once

#include "verible/verilog/CST/net.h"
#include "Dimensions.h"

using namespace verilog;
using namespace verible;

struct Wire
{
    std::string name;
    std::vector<Dimension> packed_dimensions;   // This net's packed dimensions
    std::vector<Dimension> unpacked_dimensions; // This net's unpacked

    friend std::ostream &operator<<(std::ostream &os, const Wire &wire)
    {
        os << wire.name;
        for (const auto &dim : wire.packed_dimensions)
        {
            os << dim;
        }
        for (const auto &dim : wire.unpacked_dimensions)
        {
            os << dim;
        }
        return os;
    }

    void makeWire(const Symbol &wire_node)
    {
        const auto wire_name_leaf = GetIdentifiersFromNetDeclaration(wire_node);

        name = wire_name_leaf[0]->text();

        const auto &packed = FindAllDeclarationDimensions(wire_node);
        const auto &unpacked = FindAllUnpackedDimensions(wire_node);

        packed_dimensions = GetDimensionsFromNodes(packed);
        unpacked_dimensions = GetDimensionsFromNodes(unpacked);
    }
};
