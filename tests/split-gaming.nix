# nix eval --json ./templates/default#nixosConfigurations.nixos.config --apply "$(cat tests/split-gaming.nix)"
p:
let
  d = p.specialisation.daily.configuration;
  wrappers = [ "gamemoded" "gamescope" ];
  restricted = name:
    let w = d.security.wrappers.${name}; in
    w.enable && w.owner == "root" && w.group == "gamemode"
    && w.permissions == "0750" && w.capabilities != "";
  inGroup = user: builtins.elem "gamemode" d.users.users.${user}.extraGroups;
  file = d.home-manager.users.player.xdg.configFile."wayvr/conf.d/zzz-player-vram.yaml";
in
assert p.myOS.profile == "paranoid" && d.myOS.profile == "daily";
assert !(p.home-manager.users ? player) && !(d.home-manager.users ? ghost);
assert builtins.all (name: !(builtins.hasAttr name p.security.wrappers)) wrappers;
assert builtins.all restricted wrappers && inGroup "player" && !(inGroup "ghost");
assert file.enable && file.text == "screen_render_down: true\nscreen_max_height: 900\n";
{
  daily = d.system.build.toplevel.drvPath;
  paranoid = p.system.build.toplevel.drvPath;
}
