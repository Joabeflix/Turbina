"""Catálogo de programas. IDs conferidos com `winget show`; links são dos sites oficiais."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class App:
    id: str
    name: str
    category: str
    description: str
    homepage: str = ""
    direct_url: str = ""  # instalador oficial, usado se o winget não estiver disponível
    github: str = ""  # "dono/repo" para baixar a última release oficial
    asset_suffix: str = ""
    as_user: bool = False  # instaladores que se recusam a rodar como administrador

    @property
    def in_winget(self) -> bool:
        return not self.github


BROWSERS = "Navegadores"
REMOTE = "Acesso remoto"
ZIP = "Compactadores"
OFFICE = "Escritório e PDF"
CHAT = "Comunicação"
MEDIA = "Mídia e criação"
UTILS = "Utilitários"
SECURITY = "Segurança e backup"
GAMES = "Jogos"
RUNTIMES = "Componentes (runtimes)"
DEV = "Desenvolvimento"

APPS: tuple[App, ...] = (
    App("Google.Chrome", "Google Chrome", BROWSERS, "Navegador do Google.", "https://www.google.com/chrome/",
        direct_url="https://dl.google.com/chrome/install/latest/chrome_installer.exe"),
    App("Mozilla.Firefox", "Mozilla Firefox", BROWSERS, "Navegador livre com foco em privacidade.",
        "https://www.mozilla.org/firefox/",
        direct_url="https://download.mozilla.org/?product=firefox-latest-ssl&os=win64&lang=pt-BR"),
    App("Brave.Brave", "Brave", BROWSERS, "Bloqueia anúncios e rastreadores.", "https://brave.com/"),
    App("Opera.Opera", "Opera", BROWSERS, "Com VPN e barra lateral.", "https://www.opera.com/"),
    App("Opera.OperaGX", "Opera GX", BROWSERS, "Navegador gamer com limitador de RAM.", "https://www.opera.com/gx"),
    App("Vivaldi.Vivaldi", "Vivaldi", BROWSERS, "Altamente personalizável.", "https://vivaldi.com/"),

    App("AnyDesk.AnyDesk", "AnyDesk", REMOTE, "Acesso remoto leve e rápido.", "https://anydesk.com/",
        direct_url="https://download.anydesk.com/AnyDesk.exe"),
    App("rustdesk", "RustDesk", REMOTE, "Acesso remoto livre e de código aberto.", "https://rustdesk.com/",
        github="rustdesk/rustdesk", asset_suffix="-x86_64.exe"),
    App("TeamViewer.TeamViewer", "TeamViewer", REMOTE, "Suporte remoto (grátis para uso pessoal).",
        "https://www.teamviewer.com/"),
    App("Parsec.Parsec", "Parsec", REMOTE, "Acesso remoto de baixa latência para jogos.", "https://parsec.app/"),

    App("RARLab.WinRAR", "WinRAR", ZIP, "Compactador clássico (versão de avaliação).",
        "https://www.win-rar.com/download.html"),
    App("7zip.7zip", "7-Zip", ZIP, "Gratuito, abre RAR, ZIP, 7z e ISO.", "https://www.7-zip.org/"),
    App("M2Team.NanaZip", "NanaZip", ZIP, "7-Zip com visual do Windows 11.", "https://github.com/M2Team/NanaZip"),

    App("Microsoft.Office", "Microsoft 365 Apps", OFFICE, "Word, Excel, PowerPoint. Exige assinatura/licença.",
        "https://www.office.com/"),
    App("TheDocumentFoundation.LibreOffice", "LibreOffice", OFFICE, "Pacote office gratuito e completo.",
        "https://pt-br.libreoffice.org/"),
    App("ONLYOFFICE.DesktopEditors", "ONLYOFFICE", OFFICE, "Grátis, muito compatível com formatos Microsoft.",
        "https://www.onlyoffice.com/"),
    App("Adobe.Acrobat.Reader.64-bit", "Adobe Acrobat Reader", OFFICE, "Leitor de PDF da Adobe.",
        "https://get.adobe.com/br/reader/"),
    App("SumatraPDF.SumatraPDF", "Sumatra PDF", OFFICE, "Leitor de PDF levíssimo.",
        "https://www.sumatrapdfreader.org/"),
    App("Foxit.FoxitReader", "Foxit PDF Reader", OFFICE, "PDF com anotações e assinatura.",
        "https://www.foxit.com/pdf-reader/"),
    App("Notepad++.Notepad++", "Notepad++", OFFICE, "Editor de texto avançado.", "https://notepad-plus-plus.org/"),

    App("Zoom.Zoom", "Zoom", CHAT, "Videoconferência.", "https://zoom.us/"),
    App("Microsoft.Teams", "Microsoft Teams", CHAT, "Reuniões e chat de trabalho.", "https://www.microsoft.com/teams"),
    App("9NKSQGP7F2NH", "WhatsApp", CHAT, "App oficial pela Microsoft Store.", "https://www.whatsapp.com/download"),
    App("Telegram.TelegramDesktop", "Telegram", CHAT, "Mensagens e canais.", "https://desktop.telegram.org/"),
    App("Discord.Discord", "Discord", CHAT, "Voz e chat para comunidades.", "https://discord.com/"),
    App("SlackTechnologies.Slack", "Slack", CHAT, "Chat para equipes.", "https://slack.com/"),
    App("Mozilla.Thunderbird", "Thunderbird", CHAT, "Cliente de e-mail livre.", "https://www.thunderbird.net/"),

    App("VideoLAN.VLC", "VLC", MEDIA, "Toca praticamente qualquer vídeo.", "https://www.videolan.org/vlc/"),
    App("CodecGuide.K-LiteCodecPack.Standard", "K-Lite Codec Pack", MEDIA, "Codecs e Media Player Classic.",
        "https://codecguide.com/"),
    App("Spotify.Spotify", "Spotify", MEDIA, "Música e podcasts.", "https://www.spotify.com/", as_user=True),
    App("OBSProject.OBSStudio", "OBS Studio", MEDIA, "Gravação de tela e lives.", "https://obsproject.com/"),
    App("ShareX.ShareX", "ShareX", MEDIA, "Capturas de tela avançadas.", "https://getsharex.com/"),
    App("Greenshot.Greenshot", "Greenshot", MEDIA, "Capturas de tela simples.", "https://getgreenshot.org/"),
    App("IrfanSkiljan.IrfanView", "IrfanView", MEDIA, "Visualizador de imagens rápido.", "https://www.irfanview.com/"),
    App("GIMP.GIMP.3", "GIMP", MEDIA, "Editor de imagens livre.", "https://www.gimp.org/"),
    App("HandBrake.HandBrake", "HandBrake", MEDIA, "Conversor de vídeo.", "https://handbrake.fr/"),
    App("Audacity.Audacity", "Audacity", MEDIA, "Editor de áudio.", "https://www.audacityteam.org/"),

    App("Microsoft.PowerToys", "PowerToys", UTILS, "Utilitários oficiais da Microsoft.",
        "https://learn.microsoft.com/windows/powertoys/"),
    App("voidtools.Everything", "Everything", UTILS, "Busca instantânea de arquivos.", "https://www.voidtools.com/"),
    App("AntibodySoftware.WizTree", "WizTree", UTILS, "Mostra o que ocupa o disco.", "https://diskanalyzer.com/"),
    App("Klocman.BulkCrapUninstaller", "Bulk Crap Uninstaller", UTILS, "Desinstalação em massa e limpa.",
        "https://www.bcuninstaller.com/"),
    App("RevoUninstaller.RevoUninstaller", "Revo Uninstaller", UTILS, "Remove sobras de programas.",
        "https://www.revouninstaller.com/"),
    App("CPUID.CPU-Z", "CPU-Z", UTILS, "Detalhes do processador e memória.", "https://www.cpuid.com/"),
    App("TechPowerUp.GPU-Z", "GPU-Z", UTILS, "Detalhes da placa de vídeo.", "https://www.techpowerup.com/gpuz/"),
    App("CPUID.HWMonitor", "HWMonitor", UTILS, "Temperaturas e voltagens.", "https://www.cpuid.com/"),
    App("REALiX.HWiNFO", "HWiNFO", UTILS, "Diagnóstico completo do hardware.", "https://www.hwinfo.com/"),
    App("CrystalDewWorld.CrystalDiskInfo", "CrystalDiskInfo", UTILS, "Saúde do HD/SSD.",
        "https://crystalmark.info/"),
    App("CrystalDewWorld.CrystalDiskMark", "CrystalDiskMark", UTILS, "Teste de velocidade do disco.",
        "https://crystalmark.info/"),
    App("Rufus.Rufus", "Rufus", UTILS, "Cria pendrive de instalação.", "https://rufus.ie/"),
    App("Ventoy.Ventoy", "Ventoy", UTILS, "Pendrive com várias ISOs.", "https://www.ventoy.net/"),
    App("qBittorrent.qBittorrent", "qBittorrent", UTILS, "Cliente torrent sem anúncios.",
        "https://www.qbittorrent.org/"),
    App("Google.GoogleDrive", "Google Drive", UTILS, "Sincronização de arquivos.",
        "https://www.google.com/drive/download/"),
    App("Dropbox.Dropbox", "Dropbox", UTILS, "Sincronização de arquivos.", "https://www.dropbox.com/"),

    App("Malwarebytes.Malwarebytes", "Malwarebytes", SECURITY, "Varredura contra malware.",
        "https://www.malwarebytes.com/"),
    App("Bitwarden.Bitwarden", "Bitwarden", SECURITY, "Gerenciador de senhas.", "https://bitwarden.com/"),
    App("BleachBit.BleachBit", "BleachBit", SECURITY, "Limpeza e privacidade.", "https://www.bleachbit.org/"),
    App("Microsoft.Sysinternals.Autoruns", "Autoruns", SECURITY, "Tudo que inicia com o Windows.",
        "https://learn.microsoft.com/sysinternals/downloads/autoruns"),
    App("Microsoft.Sysinternals.ProcessExplorer", "Process Explorer", SECURITY, "Gerenciador de processos avançado.",
        "https://learn.microsoft.com/sysinternals/downloads/process-explorer"),
    App("OO-Software.ShutUp10", "O&O ShutUp10++", SECURITY, "Painel extra de privacidade.",
        "https://www.oo-software.com/shutup10"),

    App("Valve.Steam", "Steam", GAMES, "Loja de jogos da Valve.", "https://store.steampowered.com/about/"),
    App("EpicGames.EpicGamesLauncher", "Epic Games", GAMES, "Loja da Epic.", "https://store.epicgames.com/"),
    App("GOG.Galaxy", "GOG Galaxy", GAMES, "Loja sem DRM.", "https://www.gog.com/galaxy"),
    App("ElectronicArts.EADesktop", "EA app", GAMES, "Jogos da EA.", "https://www.ea.com/ea-app"),
    App("Ubisoft.Connect", "Ubisoft Connect", GAMES, "Jogos da Ubisoft.", "https://ubisoftconnect.com/"),
    App("Playnite.Playnite", "Playnite", GAMES, "Todas as bibliotecas em um lugar.", "https://playnite.link/"),
    App("Guru3D.Afterburner", "MSI Afterburner", GAMES, "Monitoramento e overclock.",
        "https://www.msi.com/Landing/afterburner"),

    App("Microsoft.VCRedist.2015+.x64", "Visual C++ 2015-2022 x64", RUNTIMES, "Exigido por muitos jogos e apps.",
        "https://learn.microsoft.com/cpp/windows/latest-supported-vc-redist"),
    App("Microsoft.VCRedist.2015+.x86", "Visual C++ 2015-2022 x86", RUNTIMES, "Versão 32 bits.",
        "https://learn.microsoft.com/cpp/windows/latest-supported-vc-redist"),
    App("Microsoft.DirectX", "DirectX (runtime legado)", RUNTIMES, "Para jogos antigos.",
        "https://www.microsoft.com/download/details.aspx?id=35"),
    App("Microsoft.DotNet.DesktopRuntime.8", ".NET Desktop Runtime 8", RUNTIMES, "LTS para apps .NET.",
        "https://dotnet.microsoft.com/download"),
    App("Microsoft.DotNet.DesktopRuntime.10", ".NET Desktop Runtime 10", RUNTIMES, "LTS mais recente.",
        "https://dotnet.microsoft.com/download"),
    App("Oracle.JavaRuntimeEnvironment", "Java (JRE)", RUNTIMES, "Necessário para sistemas em Java.",
        "https://www.java.com/"),
    App("Intel.IntelDriverAndSupportAssistant", "Intel Driver & Support", RUNTIMES, "Atualiza drivers Intel.",
        "https://www.intel.com/content/www/us/en/support/detect.html"),

    App("Microsoft.VisualStudioCode", "VS Code", DEV, "Editor de código.", "https://code.visualstudio.com/"),
    App("Git.Git", "Git", DEV, "Controle de versão.", "https://git-scm.com/"),
    App("Python.Python.3.13", "Python 3.13", DEV, "Linguagem Python.", "https://www.python.org/"),
    App("OpenJS.NodeJS.LTS", "Node.js LTS", DEV, "Runtime JavaScript.", "https://nodejs.org/"),
    App("Microsoft.WindowsTerminal", "Windows Terminal", DEV, "Terminal moderno.",
        "https://github.com/microsoft/terminal"),
    App("PuTTY.PuTTY", "PuTTY", DEV, "Cliente SSH.", "https://www.putty.org/"),
    App("WinSCP.WinSCP", "WinSCP", DEV, "Transferência SFTP/FTP.", "https://winscp.net/"),
    App("Docker.DockerDesktop", "Docker Desktop", DEV, "Contêineres.", "https://www.docker.com/"),
)

BUNDLES: dict[str, tuple[str, ...]] = {
    "PC novo essencial": (
        "Google.Chrome", "7zip.7zip", "VideoLAN.VLC", "Adobe.Acrobat.Reader.64-bit",
        "Microsoft.VCRedist.2015+.x64", "Microsoft.VCRedist.2015+.x86", "AnyDesk.AnyDesk",
    ),
    "Escritório": (
        "Google.Chrome", "RARLab.WinRAR", "ONLYOFFICE.DesktopEditors", "Adobe.Acrobat.Reader.64-bit",
        "AnyDesk.AnyDesk", "9NKSQGP7F2NH", "Zoom.Zoom",
    ),
    "Gamer": (
        "Valve.Steam", "EpicGames.EpicGamesLauncher", "Discord.Discord", "7zip.7zip",
        "Microsoft.VCRedist.2015+.x64", "Microsoft.VCRedist.2015+.x86", "Microsoft.DirectX",
        "Guru3D.Afterburner",
    ),
    "Técnico de suporte": (
        "AnyDesk.AnyDesk", "rustdesk", "7zip.7zip", "CPUID.CPU-Z", "CrystalDewWorld.CrystalDiskInfo",
        "REALiX.HWiNFO", "Rufus.Rufus", "Microsoft.Sysinternals.Autoruns", "AntibodySoftware.WizTree",
    ),
    "Desenvolvedor": (
        "Microsoft.VisualStudioCode", "Git.Git", "Python.Python.3.13", "OpenJS.NodeJS.LTS",
        "Microsoft.WindowsTerminal", "Google.Chrome",
    ),
}
