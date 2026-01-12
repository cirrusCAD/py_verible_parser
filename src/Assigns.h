#pragma once

#include "verible/verilog/CST/expression.h"
#include "utils.h"

struct Assign
{
    std::string lhs;
    std::list<std::string> rhs;

    void makeAssign(const Symbol &assign)
    {
        const auto &assignS = SymbolCastToNode(assign);

        int i = 0;
        for (const auto &expr : FindAllReferenceFullExpressions(assignS))
        {
            const auto &exprS = SymbolCastToNode(*expr.match);
            std::string temp = std::string(StringSpanOfSymbol(exprS));
            std::string fixed = ReplaceBrackets(temp);

            if (i == 0)
            {
                lhs = fixed;
            }
            else
            {
                rhs.push_back(fixed);
            }

            i++;
        }
    }

    friend std::ostream &operator<<(std::ostream &os, const Assign &assign)
    {
        os << "Assign : " << assign.lhs << " -> " << JoinStrings(assign.rhs);
        return os;
    }
};
