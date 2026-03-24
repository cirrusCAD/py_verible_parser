#pragma once

#include <fstream>

#include "absl/strings/numbers.h"
#include "verible/verilog/CST/dimensions.h"
#include "verible/common/analysis/syntax-tree-search.h"
#include "verible/common/text/token-info.h"
#include "verible/verilog/CST/verilog-matchers.h"
#include "verible/verilog/CST/verilog-nonterminals.h"

using namespace verilog;
using namespace verible;

struct DimensionRange
{
    int64_t msb;
    int64_t lsb;
};

using Dimension = std::variant<std::string_view, size_t, DimensionRange>;

// static std::vector<Dimension> MaxDimensions(
//     const std::vector<Dimension> &first, const std::vector<Dimension>
//                                              &second);

// template <typename T, typename U>
// static Dimension MaxDimension(const T first, const U second)
// {
//     return first;
// }

// // Returns the greater of the two given dimensions.
// template <>
// Dimension MaxDimension(const size_t first, const size_t second)
// {
//     return std::max(first, second);
// }

// // Returns a range that can fit the two given dimensions.
// template <>
// Dimension MaxDimension(const DimensionRange first,
//                        const DimensionRange second)
// {
//     int64_t max = std::max({first.msb, first.lsb, second.msb, second.lsb});
//     int64_t min = std::min({first.msb, first.lsb, second.msb, second.lsb});
//     if (first.msb >= first.lsb)
//     {
//         return DimensionRange{.msb = max, .lsb = min};
//     }
//     return DimensionRange{.msb = min, .lsb = max};
// }

// // Converts the first dimension to a DimensionRange, and then returns the
// // maximum of it and the given range.
// template <>
// Dimension MaxDimension(const size_t first, const DimensionRange second)
// {

//     return MaxDimension(
//         DimensionRange{.msb = static_cast<int64_t>(first) - 1, .lsb = 0}, second);
// }

// // Converts the second dimension to a DimensionRange, and then returns the
// // maximum of it and the given range.
// template <>
// Dimension MaxDimension(const DimensionRange first, const size_t second)
// {

//     return MaxDimension(
//         first, DimensionRange{.msb = static_cast<int64_t>(second) - 1, .lsb = 0});
// }

// std::vector<Dimension> MaxDimensions(const std::vector<Dimension> &first,
//                                      const std::vector<Dimension> &second)
// {
//     if (first.empty() && second.size() == 1)
//         return second;
//     if (second.empty() && first.size() == 1)
//         return first;
//     if (first.size() != second.size())
//         LOG(ERROR) << "Mismatched dimensions";
//     std::vector<Dimension> dims;
//     auto it1 = first.begin(), it2 = second.begin();
//     while (it1 != first.end() && it2 != second.end())
//     {
//         const auto dims1 = *it1, dims2 = *it2;
//         std::visit(
//             [&](const auto d1)
//             {
//                 std::visit(
//                     [&](const auto d2)
//                     { dims.push_back(MaxDimension(d1, d2)); },
//                     dims2);
//             },
//             dims1);
//         ++it1;
//         ++it2;
//     }
//     return dims;
// }

std::ostream &operator<<(std::ostream &os, const DimensionRange range)
{
    os << range.msb << ":" << range.lsb;
    return os;
}

std::ostream &operator<<(std::ostream &os, const Dimension dim)
{
    std::visit([&os](auto &&arg)
               { os << '<' << arg << '>'; }, dim);
    return os;
}

std::vector<Dimension> GetDimensionsFromNodes(
    const std::vector<TreeSearchMatch> &dimension_nodes)
{
    std::vector<Dimension> dimensions;
    dimensions.reserve(dimension_nodes.size());
    for (auto &dimension : dimension_nodes)
    {
        for (const auto &scalar :
             SearchSyntaxTree(*dimension.match, NodekDimensionScalar()))
        {
            size_t size;
            const Symbol &scalar_value = *SymbolCastToNode(*scalar.match)[1];
            const std::string_view span = StringSpanOfSymbol(scalar_value);
            const bool result = absl::SimpleAtoi(span, &size);
            dimensions.push_back(result ? Dimension{size} : Dimension{span});
        }
        for (const auto &range :
             SearchSyntaxTree(*dimension.match, NodekDimensionRange()))
        {
            const Symbol *left = GetDimensionRangeLeftBound(*range.match);
            const Symbol *right = GetDimensionRangeRightBound(*range.match);
            int64_t msb, lsb;
            const bool left_result =
                absl::SimpleAtoi(StringSpanOfSymbol(*left), &msb);
            const bool right_result =
                absl::SimpleAtoi(StringSpanOfSymbol(*right), &lsb);
            if (left_result && right_result)
            {
                dimensions.push_back(DimensionRange{.msb = msb, .lsb = lsb});
            }
            else
            {
                const std::string_view left_span = StringSpanOfSymbol(*left);
                const std::string_view right_span = StringSpanOfSymbol(*right);
                dimensions.push_back(std::string_view{
                    &*left_span.begin(), static_cast<size_t>(std::distance(
                                             left_span.begin(), right_span.end()))});
            }
        }
    }
    return dimensions;
}