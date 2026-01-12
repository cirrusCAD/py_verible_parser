#pragma once

#include <fstream>

#include "Modules.h"
#include "Configurations.h"


using namespace verible;
using namespace verilog;


struct SysVerilog
{
    // Modules modules;
    std::map<std::string, Module> modules;
    Configurations configurations;

    void makeSVModules(const Symbol &syntax_tree) {
        makeModules(syntax_tree);
        configurations.makeConfigurations(syntax_tree);        
    }

    void setupModuleConfigs() {
        auto configs_ptr = std::make_shared<Configurations>(configurations);
        for (auto &[moduleName, module] : modules)
        {
            module.configs = configs_ptr;
        }          
    }
    
    void makeModules(const Symbol &syntax_tree)
    {
        const auto &mod_decl = FindAllModuleDeclarations(syntax_tree);
        for (const auto &module : mod_decl)
        {
            Module mod;
            mod.makeModule(*module.match);
            modules.insert(std::pair(mod.name, mod));         
        }
    }   

    // std::ostream &operator<<(std::ostream &os)
    // {
    //     os << "SysVerilog contains:\n";
    //     os << "Modules:\n";
    //     for (const auto &[moduleName, module] : modules.modules)
    //     {
    //         os << module;
    //     }
    //     os << "Configurations:\n";
    //     for (const auto &[configName, config] : configurations.configs)
    //     {
    //         os << config;
    //     }
    //     return os;
    // }

    // std::set<std::string> instanceCells()
    // {
    //     std::set<std::string> result;

    //     for (const auto &[moduleName, module] : modules.modules)
    //     {
    //     for (const auto &cell : module.instanceCells)
    //     {
    //         result.insert(cell);
    //     }
    //     }

    //     return result;
    // }

    // std::set<Module> topModule()
    // {
    //     std::set<std::string> instCells = instanceCells();

    //     std::set<Module> result;
    //     for (const auto &[moduleName, module] : modules.modules)
    //     {
    //     if (instCells.count(moduleName) == 0)
    //     {
    //         result.insert(module);
    //     }
    //     }

    //     return result;
    // }

    // std::set<std::string> undefinedCells()
    // {
    //     std::set<std::string> instantiatedModules = instanceCells();

    //     std::set<std::string> definedModules;

    //     std::set<std::string> result;

    //     for (const auto &[moduleName, module] : modules.modules)
    //     {
    //     definedModules.insert(moduleName);
    //     }

    //     for (const auto &moduleName : instantiatedModules)
    //     {
    //     if (definedModules.count(moduleName) == 0)
    //     {
    //         result.insert(moduleName);
    //     }
    //     }

    //     return result;
    // }

    // void buildOrder_iter(const std::string &moduleName,
    //                     std::map<std::string, std::list<int>> &result,
    //                     const std::set<std::string> &undefinedCells,
    //                     int depth)
    // {

    //     auto it = modules.modules.find(moduleName);
    //     if (it == modules.modules.end())
    //     return;

    //     const auto &module = it->second;

    //     for (const auto &cell : module.instanceCells)
    //     {
    //     if (undefinedCells.count(cell) > 0)
    //     {
    //         // std::cout << "Cell " << module.name << " Undefined cell found: " << cell << std::endl;
    //         continue;
    //     }
    //     // std::cout << "Cell " << module.name << " Defined cell found: " << cell << std::endl;
    //     buildOrder_iter(cell, result, undefinedCells, depth + 1);
    //     }

    //     result[module.name].push_back(depth);
    // }

    // std::map<std::string, std::map<int, std::list<Module>>> buildOrder()
    // {
    //     std::map<std::string, std::map<int, std::list<Module>>> final_result;
    //     auto topModules = SvVerilog::topModule();
    //     auto undefinedCells = SvVerilog::undefinedCells();

    //     for (const auto &topModule : topModules)
    //     {
    //     std::map<std::string, std::list<int>> result;

    //     for (const auto &[moduleName, module] : modules.modules)
    //     {
    //         if (module.areAllInstancesUndefined(undefinedCells))
    //         result[moduleName].push_back(9999999);
    //     }

    //     buildOrder_iter(topModule.name, result, undefinedCells, 0);

    //     for (const auto &[moduleName, listOfDepth] : result)
    //     {
    //         int depth = *std::max_element(listOfDepth.begin(), listOfDepth.end());

    //         std::cout << "Module " << moduleName << " Depth: " << std::to_string(depth) << " list of depth : " << JoinIntStrings(listOfDepth, ", ") << std::endl;

    //         auto it = modules.modules.find(moduleName);
    //         if (it == modules.modules.end())
    //         continue;

    //         const auto &module = it->second;
    //         final_result[topModule.name][depth].push_back(module);
    //     }

    //     for (const auto &[depth, modules] : final_result[topModule.name])
    //     {
    //         std::cout << "Top Module " << topModule.name << " Depth: " << std::to_string(depth) << " Modules : ";
    //         for (const auto &m : modules)
    //         {
    //         std::cout << m.name << ", ";
    //         }
    //         std::cout << std::endl;
    //     }
    //     }

    //     return final_result;
    // }

    // std::set<Module> undefinedInstanceCells()
    // {
    //     std::set<Module> result;

    //     auto undefined = undefinedCells();

    //     for (const auto &[moduleName, module] : modules.module)
    //     {
    //     bool flag = module.areAllInstancesUndefined(undefined);
    //     if (flag)
    //         result.insert(module);
    //     }

    //     return result;
    // }
};
