'use strict';
const APP_GROUPS = {
  code: [
    ['code.exe', 'VS Code'], ['code - insiders.exe', 'VS Code Insiders'], ['cursor.exe', 'Cursor'],
    ['windsurf.exe', 'Windsurf'], ['sublime_text.exe', 'Sublime Text'], ['notepad++.exe', 'Notepad++'],
    ['devenv.exe', 'Visual Studio'], ['idea64.exe', 'IntelliJ IDEA'], ['idea.exe', 'IntelliJ IDEA'],
    ['pycharm64.exe', 'PyCharm'], ['pycharm.exe', 'PyCharm'], ['webstorm64.exe', 'WebStorm'],
    ['webstorm.exe', 'WebStorm'], ['goland64.exe', 'GoLand'], ['goland.exe', 'GoLand'],
    ['clion64.exe', 'CLion'], ['clion.exe', 'CLion'], ['rider64.exe', 'Rider'], ['rider.exe', 'Rider'],
    ['studio64.exe', 'Android Studio'], ['zed.exe', 'Zed'], ['rstudio.exe', 'RStudio'], ['matlab.exe', 'MATLAB'],
    ['windowsterminal.exe', 'Windows Terminal'], ['wt.exe', 'Windows Terminal'], ['cmd.exe', '命令提示符'],
    ['powershell.exe', 'PowerShell'], ['pwsh.exe', 'PowerShell'], ['conhost.exe', '控制台'],
    ['alacritty.exe', 'Alacritty'], ['wezterm-gui.exe', 'WezTerm'], ['obsidian.exe', 'Obsidian'],
  ],
  office: [
    ['winword.exe', 'Word'], ['excel.exe', 'Excel'], ['powerpnt.exe', 'PowerPoint'], ['onenote.exe', 'OneNote'],
    ['outlook.exe', 'Outlook'], ['wps.exe', 'WPS 文字'], ['et.exe', 'WPS 表格'], ['wpp.exe', 'WPS 演示'],
    ['wpsoffice.exe', 'WPS Office'], ['notepad.exe', '记事本'], ['acrobat.exe', 'Acrobat'],
    ['acrord32.exe', 'Acrobat Reader'], ['sumatrapdf.exe', 'SumatraPDF'], ['foxitreader.exe', 'Foxit Reader'],
    ['foxit pdf reader.exe', 'Foxit Reader'], ['typora.exe', 'Typora'], ['xmind.exe', 'Xmind'],
    ['notion.exe', 'Notion'], ['photoshop.exe', 'Photoshop'], ['illustrator.exe', 'Illustrator'],
    ['figma.exe', 'Figma'],
  ],
  meeting: [
    ['zoom.exe', 'Zoom'], ['teams.exe', 'Teams'], ['ms-teams.exe', 'Teams'], ['wemeetapp.exe', '腾讯会议'],
    ['wemeet.exe', '腾讯会议'], ['webex.exe', 'Webex'], ['webexmta.exe', 'Webex'],
    ['gotomeeting.exe', 'GoTo Meeting'], ['bluejeans.exe', 'BlueJeans'],
  ],
  media: [
    ['vlc.exe', 'VLC'], ['potplayermini64.exe', 'PotPlayer'], ['potplayermini.exe', 'PotPlayer'],
    ['mpc-hc64.exe', 'MPC-HC'], ['mpc-be64.exe', 'MPC-BE'], ['mpv.exe', 'mpv'],
    ['wmplayer.exe', 'Windows Media Player'], ['kmplayer.exe', 'KMPlayer'], ['qqmusic.exe', 'QQ音乐'],
    ['cloudmusic.exe', '网易云音乐'], ['spotify.exe', 'Spotify'], ['foobar2000.exe', 'foobar2000'],
    ['aimp.exe', 'AIMP'], ['itunes.exe', 'iTunes'], ['musicbee.exe', 'MusicBee'],
    ['bilibili.exe', '哔哩哔哩'], ['哔哩哔哩.exe', '哔哩哔哩'], ['douyin.exe', '抖音'],
    ['抖音.exe', '抖音'], ['iqiyi.exe', '爱奇艺'], ['qyclient.exe', '爱奇艺'], ['youku.exe', '优酷'],
    ['qqvideo.exe', '腾讯视频'], ['tencentvideo.exe', '腾讯视频'], ['tidal.exe', 'TIDAL'],
  ],
  game: [
    ['steam.exe', 'Steam'], ['steamwebhelper.exe', 'Steam'], ['epicgameslauncher.exe', 'Epic Games'],
    ['battle.net.exe', '战网'], ['wegame.exe', 'WeGame'], ['galaxyclient.exe', 'GOG Galaxy'],
    ['origin.exe', 'Origin'], ['eadesktop.exe', 'EA app'], ['ubisoftconnect.exe', 'Ubisoft Connect'],
    ['leagueclient.exe', '英雄联盟'], ['leagueclientux.exe', '英雄联盟'], ['cs2.exe', 'CS2'],
    ['dota2.exe', 'Dota 2'], ['genshinimpact.exe', '原神'], ['yuanshen.exe', '原神'],
    ['starrail.exe', '崩坏：星穹铁道'], ['honkaistarrail.exe', '崩坏：星穹铁道'],
    ['zenlesszonezero.exe', '绝区零'], ['valorant-win64-shipping.exe', '无畏契约'],
  ],
  browser: [
    ['chrome.exe', 'Chrome'], ['msedge.exe', 'Edge'], ['firefox.exe', 'Firefox'], ['brave.exe', 'Brave'],
    ['opera.exe', 'Opera'], ['opera_gx.exe', 'Opera GX'], ['vivaldi.exe', 'Vivaldi'], ['arc.exe', 'Arc'],
    ['chromium.exe', 'Chromium'], ['iexplore.exe', 'Internet Explorer'], ['360se.exe', '360 浏览器'],
    ['360chrome.exe', '360 极速浏览器'], ['qqbrowser.exe', 'QQ 浏览器'], ['sogouexplorer.exe', '搜狗浏览器'],
    ['2345explorer.exe', '2345 浏览器'], ['maxthon.exe', '傲游浏览器'], ['waterfox.exe', 'Waterfox'],
    ['librewolf.exe', 'LibreWolf'], ['floorp.exe', 'Floorp'], ['zen.exe', 'Zen Browser'],
  ],
  chat: [
    ['wechat.exe', '微信'], ['weixin.exe', '微信'], ['wxwork.exe', '企业微信'], ['qq.exe', 'QQ'],
    ['qqnt.exe', 'QQ'], ['tim.exe', 'TIM'], ['telegram.exe', 'Telegram'], ['discord.exe', 'Discord'],
    ['slack.exe', 'Slack'], ['dingtalk.exe', '钉钉'], ['feishu.exe', '飞书'], ['lark.exe', '飞书'],
    ['whatsapp.exe', 'WhatsApp'], ['line.exe', 'LINE'], ['skype.exe', 'Skype'], ['signal.exe', 'Signal'],
    ['element.exe', 'Element'], ['kook.exe', 'KOOK'], ['yy.exe', 'YY'],
  ],
  sensitive: [
    ['1password.exe', '1Password'], ['keepass.exe', 'KeePass'], ['keepass2.exe', 'KeePass'],
    ['keepassxc.exe', 'KeePassXC'], ['bitwarden.exe', 'Bitwarden'], ['lastpass.exe', 'LastPass'],
    ['dashlane.exe', 'Dashlane'], ['nordpass.exe', 'NordPass'], ['enpass.exe', 'Enpass'],
    ['roboform.exe', 'RoboForm'], ['veracrypt.exe', 'VeraCrypt'], ['truecrypt.exe', 'TrueCrypt'],
    ['mstsc.exe', '远程桌面'], ['putty.exe', 'PuTTY'], ['winscp.exe', 'WinSCP'], ['securecrt.exe', 'SecureCRT'],
    ['credentialuibroker.exe', 'Windows 凭据'], ['logonui.exe', 'Windows 登录'], ['lockapp.exe', '锁屏'],
  ],
};

const EXE_MAP = {};
for (const cat of Object.keys(APP_GROUPS)) {
  for (const [exe, label] of APP_GROUPS[cat]) EXE_MAP[exe] = { category: cat, label };
}
// Only the local category is used. No window titles or history.
module.exports = name => EXE_MAP[String(name).toLowerCase()]?.category || 'unknown';
