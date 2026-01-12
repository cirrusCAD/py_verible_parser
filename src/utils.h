#pragma once

std::string ReplaceBrackets(const std::string &input)
{
    std::string output = input;
    std::replace(output.begin(), output.end(), '[', '<');
    std::replace(output.begin(), output.end(), ']', '>');
    return output;
}

std::string JoinStrings(const std::list<std::string> &strings,
                        const std::string &delimiter = ",")
{
    std::ostringstream joined;
    for (auto it = strings.begin(); it != strings.end(); ++it)
    {
        joined << *it;
        if (std::next(it) != strings.end())
        {
            joined << delimiter;
        }
    }
    return joined.str();
}

std::string JoinIntStrings(const std::list<int> &ints,
                           const std::string &delimiter = ",")
{
    std::ostringstream joined;
    for (auto it = ints.begin(); it != ints.end(); ++it)
    {
        joined << *it;
        if (std::next(it) != ints.end())
        {
            joined << delimiter;
        }
    }
    return joined.str();
}

bool isConcat(const Symbol &root)
{
  return SearchSyntaxTree(root, NodekConcatenationExpression()).empty() ? false : true;
}

const SyntaxTreeNode *getExpression(const Symbol &root)
{

  const auto &result = verible::GetSubtreeAsNode(root, verilog::NodeEnum::kParenGroup, 1, verilog::NodeEnum::kExpression);
  return result;
}