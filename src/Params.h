#pragma once

#include <fstream>
#include "verible/verilog/CST/parameters.h"
#include "verible/verilog/CST/dimensions.h"
#include "verible/verilog/CST/type.h"

#include "Dimensions.h"

using namespace verilog;
using namespace verible;

struct Param
{
    std::string name;
    std::string data_type;
    std::string default_value;
    std::string scope;
    std::string signedness;
    std::vector<Dimension> packed_dimensions;   // This net's packed dimensions
    std::vector<Dimension> unpacked_dimensions; // This net's unpacked

    friend std::ostream &operator<<(std::ostream &os, const Param &param)
    {
        os << "Param Name: " << param.name << " Type: " << param.data_type << " Default Value: " << param.default_value << "\n";
        return os;
    }

    void makeParam(const Symbol &param_node)
    {
        const auto param_name_leaf = GetParameterNameToken(param_node);
        if (!param_name_leaf)
            return;

        name = std::string(param_name_leaf->text());

        const auto &scope_keyword = GetParamKeyword(param_node);
        scope = scope_keyword == TK_parameter    ? "global"
                : scope_keyword == TK_localparam ? "local"
                                                 : "";

        const auto &packed = FindAllPackedDimensions(param_node);
        const auto &unpacked = FindAllUnpackedDimensions(param_node);

        packed_dimensions = GetDimensionsFromNodes(packed);
        unpacked_dimensions = GetDimensionsFromNodes(unpacked);

        const auto &symbol = GetParamTypeInfoSymbol(param_node);
        if (symbol)
        {
            // Get the full data type string (e.g., "int", "reg", "logic")
            // data_type = std::string(StringSpanOfSymbol(*symbol));

            // Try to extract signedness from the data type node
            // Check if it's a kDataType node
            if (symbol->Kind() == verible::SymbolKind::kNode)
            {
                const auto &data_type_node = verible::SymbolCastToNode(*symbol);

                // Look for signing keyword in the children
                for (const auto &child : data_type_node.children())
                {
                    if (child && child->Kind() == verible::SymbolKind::kLeaf)
                    {
                        const auto &leaf = verible::SymbolCastToLeaf(*child);
                        const auto token_enum = leaf.get().token_enum();

                        if (token_enum == TK_signed)
                        {
                            signedness = "signed";
                            break;
                        }
                        else if (token_enum == TK_unsigned)
                        {
                            signedness = "unsigned";
                            break;
                        }
                        else
                        {
                            data_type = std::string(StringSpanOfSymbol(*child));
                        }
                    }
                }

                // If no explicit signedness found, set as unspecified
                if (signedness.empty())
                {
                    signedness = "unspecified";
                }
            }
        }

        const auto *param_assignment = GetParamAssignExpression(param_node);
        default_value = param_assignment ? std::string(StringSpanOfSymbol(*param_assignment)) : "";
    }
};
