
#pragma once

#include <fstream>

#include "verible/verilog/preprocessor/verilog-preprocess.h"
#include "verible/verilog/analysis/verilog-analyzer.h"
#include "verible/common/util/file-util.h"
#include "verible/verilog/CST/verilog-tree-print.h"
#include "SysVerilog.h"

using namespace verilog;


SysVerilog parse_verilog_files( const std::vector<std::string> &filepaths, bool printTree )
{
  SysVerilog svFiles;

  const verilog::VerilogPreprocess::Config preprocess_config{
      .filter_branches = true,
  };

  const std::string &project_root = ".";

  for (const auto &file : filepaths)
  {
    std::cout << "Parsing file: " << file << std::endl;

    auto content_status = verible::file::GetContentAsMemBlock(file);
    if (!content_status.status().ok())
    {
      std::cerr << content_status.status().message() << std::endl;
      return svFiles;
    }
    std::shared_ptr<verible::MemBlock> content = std::move(*content_status);

    const auto &analyzer = VerilogAnalyzer::AnalyzeAutomaticMode(content, file, preprocess_config);

    const auto lex_status = ABSL_DIE_IF_NULL(analyzer)->LexStatus();
    const auto parse_status = analyzer->ParseStatus();

    if (!lex_status.ok() || !parse_status.ok())
    {
      const std::vector<std::string> syntax_error_messages(analyzer->LinterTokenErrorMessages(true));
      std::string msg = "Verilog syntax errors for " + file + ":\n";
      for (const auto &error_message : syntax_error_messages)
      {
        msg += error_message + "\n";
      }
      throw std::runtime_error(msg);
    }

    const auto &text_structure = analyzer->Data();
    const auto &syntax_tree = text_structure.SyntaxTree();

    if (printTree)
    {
      verilog::PrettyPrintVerilogTree(*syntax_tree, analyzer->Data().Contents(),
                                      &std::cout);
    }

    svFiles.makeSVModules(*syntax_tree);

  }

  svFiles.setupModuleConfigs();

  return svFiles;
}

