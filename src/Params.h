#pragma once

#include <fstream>
#include "verible/verilog/CST/parameters.h"
#include "verible/verilog/CST/dimensions.h"

#include "Dimensions.h"

using namespace verilog;
using namespace verible;

struct Param
{
    std::string name;
    std::string type;
    std::string expr;
    std::vector<Dimension> packed_dimensions;   // This net's packed dimensions
    std::vector<Dimension> unpacked_dimensions; // This net's unpacked

    friend std::ostream &operator<<(std::ostream &os, const Param &param)
    {
        os << "Param Name: " << param.name << " Type: " << param.type << " Expr: " << param.expr << "\n";
        return os;
    }

    void makeParam (const Symbol &param_node)
    {
        const auto param_name_leaf =
            GetParameterNameToken(param_node);
        if (!param_name_leaf)
            return;

        name = std::string(param_name_leaf->text());

        const auto &packed = FindAllDeclarationDimensions(param_node);
        const auto &unpacked = FindAllUnpackedDimensions(param_node);

        packed_dimensions = GetDimensionsFromNodes(packed);
        unpacked_dimensions = GetDimensionsFromNodes(unpacked);

        const auto &symbol = GetParamTypeInfoSymbol(param_node);
        if (symbol)
        {
            type = StringSpanOfSymbol(*symbol);
        }

        const auto *param_assignment = GetParamAssignExpression(param_node);
        if (param_assignment)
        {
            expr = std::string(StringSpanOfSymbol(*param_assignment));
        }
    }
};
