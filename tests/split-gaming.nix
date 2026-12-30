# nix eval --json ./templates/default#nixosConfigurations.nixos.config --apply "$(cat tests/split-gaming.nix)"
p:
let
  d = p.specialisation.daily.configuration;
  baseline = c:
    c.nix.settings.sandbox == true && c.nix.settings.require-sigs
    && builtins.all (user: user == "root") c.nix.settings.trusted-users
    && c.networking.firewall.enable && c.networking.firewall.trustedInterfaces == [ "lo" ];
  wrappers = [ "gamemoded" "gamescope" ];
  restricted = name:
    let w = d.security.wrappers.${name}; in
    w.enable && w.owner == "root" && w.group == "gamemode"
    && w.permissions == "0750"
    && w.capabilities == (if name == "gamemoded" then "cap_sys_nice+ep" else "cap_sys_nice+pie");
  inGroup = user: builtins.elem "gamemode" d.users.users.${user}.extraGroups;
  file = d.home-manager.users.player.xdg.configFile."wayvr/conf.d/zzz-player-vram.yaml";
in
assert baseline p && baseline d;
assert p.environment.persistence."/persist".users ? ghost;
assert !(d.environment.persistence."/persist".users ? ghost);
assert !(d.systemd.services ? "persist-persist-home-ghost-.zsh_history");
assert builtins.all (g: !(builtins.elem g p.users.users.player.extraGroups)) [ "gamemode" "realtime" ];
assert builtins.elem "realtime" d.users.users.player.extraGroups;
assert p.users.users.player.hashedPassword == "!" && d.users.users.ghost.hashedPassword == "!";
assert p.myOS.profile == "paranoid" && d.myOS.profile == "daily";
assert !(p.home-manager.users ? player) && !(d.home-manager.users ? ghost);
assert builtins.all (name: !(builtins.hasAttr name p.security.wrappers)) wrappers;
assert builtins.all restricted wrappers && inGroup "player" && !(inGroup "ghost");
assert !(p.environment.etc ? "wivrn/config.json");
assert d.services.wivrn.enable && !d.services.wivrn.config.enable;
assert builtins.fromJSON d.environment.etc."wivrn/config.json".text == {
  encoder = { encoder = "nvenc"; codec = "h265"; };
};
assert builtins.elem "-DWIVRN_USE_NVENC:BOOL=TRUE" d.services.wivrn.package.cmakeFlags;
assert file.enable && file.text == "screen_render_down: true\nscreen_max_height: 900\n";
{
  daily = d.system.build.toplevel.drvPath;
  paranoid = p.system.build.toplevel.drvPath;
}
