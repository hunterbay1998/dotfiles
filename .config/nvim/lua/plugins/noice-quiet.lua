-- Hide LSP progress popups (e.g. the repeated "pyright ✓" toasts)
return {
  "folke/noice.nvim",
  opts = {
    lsp = { progress = { enabled = false } },
  },
}
