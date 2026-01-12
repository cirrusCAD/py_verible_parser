#pragma once

#include "verible/common/analysis/syntax-tree-search.h"
#include "verible/common/text/token-info.h"
#include "verible/verilog/CST/verilog-matchers.h"
#include "verible/verilog/CST/verilog-nonterminals.h"

#include "configurationHelper.h"

using namespace verible;
using namespace verilog;


struct Rule
{
  std::string name;
  std::string value;

  friend std::ostream &operator<<(std::ostream &os, const Rule &rule)
  {
    os << "Rule : " << rule.name << " -> " << rule.value;
    return os;
  }
};

struct Configuration
{
  std::string configName;
  std::string designName;
  std::list<std::string> defaultLib;
  std::map<std::string, Rule> rules;

  Configuration() = default;

  friend std::ostream &operator<<(std::ostream &os, const Configuration &config)
  {
    os << "Config : " << config.configName << "  " << config.designName << "\n";
    return os;
  }

  Configuration(const Symbol &config)
  {
    configName = std::string(GetConfigName(config)->get().text());

    const auto &designSymbol = GetDesignName(config);
    designName = StringSpanOfSymbol(*designSymbol);

    for (const auto &rule : FindAllConfigRules(config))
    {
      makeRule(*rule.match);
    }
  }

  void makeRule(const Symbol &rule)
  {
    for (const auto &libList : FindAllLibListRules(rule))
    {
      for (const auto &libListName : FindAllLibListNames(*libList.match))
      {
        auto &node = SymbolCastToNode(*libListName.match);
        for (const auto &child : node.children())
        {
          const auto &libName = std::string(StringSpanOfSymbol(*child));
          defaultLib.push_back(libName);
        }
      }
    }

    for (const auto &cellRule : FindAllCellRules(rule))
    {
      const auto &useStr = getUseClause(rule);
      const auto &cell = getCellInstRule(*cellRule.match);

      // std::cout << "\tCell Rule : " << cell << "\n"
      //           << "\tUse : " << use << "\n";

      Rule rule;

      rule.name = cell;
      rule.value = useStr;

      rules.insert(std::pair(cell, rule));
    }

    for (const auto &instRule : FindAllInstRules(rule))
    {
      const auto &useStr = getUseClause(rule);
      const auto &inst = getCellInstRule(*instRule.match);
      // std::cout << "\tInst Rule : " << inst << "\n"
      //           << "\tUse : " << use << "\n";
      Rule rule;

      rule.name = inst;
      rule.value = useStr;
      rules.insert(std::pair(inst, rule));
    }
  }
};

struct Configurations
{
  std::map<std::string, Configuration> configs;

  void makeConfigurations(const Symbol &syntax_tree)
  {
    const auto &config_decl = FindAllConfigDeclarations(syntax_tree);
    for (const auto &config : config_decl)
    {
      Configuration cfg(*config.match);
      configs.insert(std::pair(cfg.configName, cfg));
    }
  }  
  
  std::set<std::string> defaultLibs()
  {
    std::set<std::string> result;

    for (const auto &[configName, config] : configs)
    {
      for (const auto &lib : config.defaultLib)
      {
        result.insert(lib);
      }
    }

    return result;
  }

  std::string findLibraryFromCellName(std::string cellName)
  {
    for (const auto &[configName, config] : configs)
    {
      for (const auto &[ruleName, rule] : config.rules)
      {
        if (cellName == rule.name)
        {
          return rule.value;
        }
      }
    }
    return std::string();
  }

};
