-- not in nvim-lspconfig's bundled servers; cookcli ships the server via `cook lsp`
return {
  cmd = { "cook", "lsp" },
  filetypes = { "cook" },
  root_markers = { ".git" },
}
