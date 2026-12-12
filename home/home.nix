{ pkgs, ... }:

{
  home.username = "bailey";
  home.homeDirectory = "/home/bailey";

  # The release you started Home Manager on. Don't change it later.
  home.stateVersion = "26.05";

  # Your personal apps
  home.packages = with pkgs; [
    # add apps here later, e.g. chromium
  ];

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