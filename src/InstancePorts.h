#pragma once

#include "utils.h"
#include "verible/verilog/CST/port.h"
#include "verible/verilog/CST/functions.h"

using namespace verilog;
using namespace verible;

struct InstancePort
{
    std::string portName;
    std::list<std::string> connections;

    friend std::ostream &operator<<(std::ostream &os, const InstancePort &instPort)
    {
        os << "InstPort : " << instPort.portName << " .( "
           << JoinStrings(instPort.connections) << " )";
        return os;
    }

    void makeInstancePort(const Symbol &instPort_node)
    {
        const auto &portName_stl = GetActualNamedPortName(instPort_node);

        const auto &actualParanGroup = GetActualNamedPortParenGroup(instPort_node);

        if (!portName_stl)
        {
            portName = ".*";
        }
        else
        {
            portName = portName_stl->get().text();

            if (!actualParanGroup)
                return;

            if (!isConcat(*actualParanGroup))
            {

                const auto &expression = getExpression(*actualParanGroup);

                if (expression == 0)
                    return;

                const auto &portConnection =
                    std::string(StringSpanOfSymbol(*expression));

                connections.push_back(ReplaceBrackets(portConnection));
            }
            else
            {
                for (const auto &func : FindAllFunctionOrTaskCalls(*actualParanGroup))
                {
                    std::string temp = std::string(StringSpanOfSymbol(*func.match));
                    std::string fixed = ReplaceBrackets(temp);
                    connections.push_back(fixed);
                }
            }
        }
    }
};