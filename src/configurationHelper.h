#pragma once

#include "verible/common/analysis/syntax-tree-search.h"
#include "verible/common/text/token-info.h"
#include "verible/verilog/CST/verilog-matchers.h"
#include "verible/verilog/CST/verilog-nonterminals.h"

using namespace verible;
using namespace verilog;

std::vector<verible::TreeSearchMatch> FindAllConfigDeclarations(const Symbol &root)
{
  return SearchSyntaxTree(root, NodekConfigDeclaration());
}

std::vector<verible::TreeSearchMatch> FindAllConfigRules(const Symbol &root)
{
  return SearchSyntaxTree(root, NodekConfigRuleStatement());
}

std::vector<verible::TreeSearchMatch> FindAllCellRules(const Symbol &root)
{
  return SearchSyntaxTree(root, NodekCellClause());
}

std::vector<verible::TreeSearchMatch> FindAllInstRules(const Symbol &root)
{
  return SearchSyntaxTree(root, NodekInstClause());
}

std::vector<verible::TreeSearchMatch> FindAllLibListRules(const Symbol &root)
{
  return SearchSyntaxTree(root, NodekLiblistClause());
}

std::vector<verible::TreeSearchMatch> FindAllLibListNames(const Symbol &root)
{
  return SearchSyntaxTree(root, NodekIdentifierList());
}

const SyntaxTreeLeaf *GetConfigName(const Symbol &data_declaration)
{
  return verible::GetSubtreeAsLeaf(data_declaration, verilog::NodeEnum::kConfigDeclaration, 1);
}

const SyntaxTreeNode *GetDesignName(const Symbol &data_declaration)
{
  const auto &designStatement = verible::GetSubtreeAsNode(
      data_declaration, verilog::NodeEnum::kConfigDeclaration, 3,
      verilog::NodeEnum::kDesignStatement);

  const auto &designStatementItems = verible::GetSubtreeAsNode(
      SymbolCastToNode(*designStatement), verilog::NodeEnum::kDesignStatement,
      1, verilog::NodeEnum::kDesignStatementItems);

  return designStatementItems;
}

std::string getUseClause(const Symbol &rule)
{
  const auto &useRule =
      GetSubtreeAsSymbol(rule, verilog::NodeEnum::kConfigRuleStatement, 1);
  std::string result;

  if (useRule == nullptr)
  {
    return result;
  }

  const auto &useRulesStr = std::string(StringSpanOfSymbol(*useRule));

  std::istringstream stream(useRulesStr);
  std::string token;
  bool flag = false;

  while (stream >> token)
  {
    if (flag)
    {
      result = token;
    }
    flag = true;
  }

  return result;
}

std::string getCellInstRule(const Symbol &cellInstRule)
{
  std::string result;

  const auto &cellInstRuleStr = std::string(StringSpanOfSymbol(cellInstRule));
  std::istringstream stream(cellInstRuleStr);
  std::string token;
  bool flag = false;

  while (stream >> token)
  {
    if (flag)
    {
      result = token;
    }
    flag = true;
  }

  return result;
}