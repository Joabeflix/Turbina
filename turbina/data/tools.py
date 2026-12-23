"""Ferramentas de reparo, atalhos do Windows e ferramentas externas."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Repair:
    name: str
    description: str
    commands: tuple[str, ...]  # executados em ordem pelo cmd.exe
    warning: str = ""
    encoding: str = ""  # vazio = página de código OEM


REPAIRS = (
    Repair("Verificar arquivos do sistema (SFC)", "Procura e conserta arquivos corrompidos do Windows.",
           ("sfc /scannow",), encoding="utf-16-le"),
    Repair("Reparar imagem do Windows (DISM)", "Baixa componentes íntegros. Rode antes do SFC se ele falhar.",
           ("dism /Online /Cleanup-Image /RestoreHealth",)),
    Repair("Limpar componentes antigos (WinSxS)", "Libera espaço removendo versões antigas de atualizações.",
           ("dism /Online /Cleanup-Image /StartComponentCleanup",)),
    Repair("Verificar disco (CHKDSK)", "Análise sem reiniciar.", ("chkdsk %SystemDrive% /scan",)),
    Repair("Resetar o Windows Update", "Resolve atualizações travadas ou com erro.", (
        "net stop wuauserv /y & net stop bits /y & net stop cryptsvc /y & exit /b 0",
        'if exist "%SystemRoot%\\SoftwareDistribution.old" rd /s /q "%SystemRoot%\\SoftwareDistribution.old"',
        'ren "%SystemRoot%\\SoftwareDistribution" SoftwareDistribution.old',
        'if exist "%SystemRoot%\\System32\\catroot2.old" rd /s /q "%SystemRoot%\\System32\\catroot2.old"',
        'ren "%SystemRoot%\\System32\\catroot2" catroot2.old',
        "net start cryptsvc & net start bits & net start wuauserv & exit /b 0",
    ), warning="O histórico de atualizações exibido será zerado."),
    Repair("Resetar a rede", "Winsock, pilha IP e cache DNS. Resolve 'sem internet'.",
           ("netsh winsock reset", "netsh int ip reset & exit /b 0", "ipconfig /flushdns"),
           warning="IPs e DNS manuais podem ser perdidos. Reinicie depois."),
    Repair("Limpar cache DNS", "Útil quando um site não abre.", ("ipconfig /flushdns",)),
    Repair("Recriar cache de ícones", "Conserta ícones quebrados ou em branco.", (
        "taskkill /f /im explorer.exe & "
        'del /f /q /a "%LOCALAPPDATA%\\Microsoft\\Windows\\Explorer\\iconcache_*.db" & '
        "start explorer.exe",)),
    Repair("Relatório de bateria", "Gera o relatório de saúde da bateria na área de Downloads.", (
        'powercfg /batteryreport /output "%USERPROFILE%\\Downloads\\bateria.html" && '
        'start "" "%USERPROFILE%\\Downloads\\bateria.html"',)),
    Repair("Backup dos drivers", r"Exporta os drivers para Downloads\Turbina\Drivers. Ótimo antes de formatar.", (
        'if not exist "%USERPROFILE%\\Downloads\\Turbina\\Drivers" mkdir "%USERPROFILE%\\Downloads\\Turbina\\Drivers"',
        'dism /Online /Export-Driver /Destination:"%USERPROFILE%\\Downloads\\Turbina\\Drivers"',
    )),
    Repair("Lista de programas instalados", r"Salva em Downloads\programas.json (reinstale com winget import).", (
        'winget export -o "%USERPROFILE%\\Downloads\\programas.json" --accept-source-agreements',),
        encoding="utf-8"),
)

# (nome, comando) — abertos com o shell do Windows
SHORTCUTS = (
    ("Gerenciador de Tarefas", "taskmgr"), ("Serviços", "services.msc"),
    ("Gerenciador de Dispositivos", "devmgmt.msc"), ("Gerenciamento de Disco", "diskmgmt.msc"),
    ("Configuração do Sistema", "msconfig"), ("Monitor de Recursos", "resmon"),
    ("Visualizador de Eventos", "eventvwr.msc"), ("Editor do Registro", "regedit"),
    ("Painel de Controle", "control"), ("Programas e Recursos", "appwiz.cpl"),
    ("Conexões de Rede", "ncpa.cpl"), ("Propriedades do Sistema", "sysdm.cpl"),
    ("Opções de Energia", "powercfg.cpl"), ("Recursos do Windows", "optionalfeatures"),
    ("Restauração do Sistema", "rstrui"), ("Diagnóstico de Memória", "mdsched"),
    ("Diagnóstico DirectX", "dxdiag"), ("Informações do Sistema", "msinfo32"),
    ("Limpeza de Disco", "cleanmgr"), ("Otimizar Unidades", "dfrgui"),
    ("Área de Trabalho Remota", "mstsc"), ("Windows Update", "ms-settings:windowsupdate"),
    ("Apps de Inicialização", "ms-settings:startupapps"), ("Armazenamento", "ms-settings:storagesense"),
    ("Segurança do Windows", "windowsdefender:"),
    ("Modo Deus", "shell:::{ED7BA470-8E54-465E-825C-99712043E01C}"),
)

# Projetos de terceiros executados pelo método oficial de cada um: (nome, descrição, comando PowerShell)
EXTERNAL = (
    ("WinUtil (Chris Titus)", "Caixa de ferramentas popular de tweaks e instalação (MIT).",
     "irm https://christitus.com/win | iex"),
    ("Win11Debloat (Raphire)", "Remoção avançada de bloatware e ajustes (MIT).",
     "& ([scriptblock]::Create((irm 'https://debloat.raphi.re/')))"),
)
