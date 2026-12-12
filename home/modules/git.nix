{ ... }:

{
  # Git: the name and email stamped on your commits
  programs.git = {
    enable = true;
    settings = {
      user.name = "hunterbay1998";
      user.email = "bayjmay1998@gmail.com";
      init.defaultBranch = "main";
    };
  };

  # GitHub CLI: handles logging in for git push/pull
  programs.gh = {
    enable = true;
    gitCredentialHelper.enable = true;
  };
}
