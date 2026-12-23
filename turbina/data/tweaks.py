"""Catálogo de otimizações.

Baseado em AFaustini/OtimizeWindows, ChrisTitusTech/winutil e Raphire/Win11Debloat,
revisado para ser reversível. Itens que enfraquecem o Windows sem ganho real
(SmartScreen, UAC, VSS, proteção LSA, bloqueio de cache de navegador) ficaram de fora.
"""

from __future__ import annotations

from ..core.actions import Command, Reg, Service, Task
from ..core.models import Tweak

PRIVACY = "Privacidade"
ADS = "Anúncios e sugestões"
AI = "IA (Copilot / Recall)"
EXPLORER = "Explorador de Arquivos"
TASKBAR = "Barra de tarefas e Iniciar"
LOOK = "Aparência"
PERF = "Desempenho"
GAMES = "Jogos"
EDGE = "Microsoft Edge"
SERVICES = "Serviços"
SYSTEM = "Sistema e energia"

HKCU_CV = r"HKCU\Software\Microsoft\Windows\CurrentVersion"
HKLM_CV = r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion"
POLICIES = r"HKLM\SOFTWARE\Policies\Microsoft\Windows"
ADV = HKCU_CV + r"\Explorer\Advanced"
CDM = HKCU_CV + r"\ContentDeliveryManager"
THEMES = HKCU_CV + r"\Themes\Personalize"
DESKTOP = r"HKCU\Control Panel\Desktop"
MOUSE = r"HKCU\Control Panel\Mouse"
EDGE_POLICY = r"HKLM\SOFTWARE\Policies\Microsoft\Edge"
CONTROL = r"HKLM\SYSTEM\CurrentControlSet\Control"
SYSTEM_PROFILE = r"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile"

W11 = 22000
ULTIMATE_GUID = "7b1a3c2e-5f4d-4e8a-9c61-2d0f8a9b4e17"
BALANCED_GUID = "381b4222-f694-41f0-9685-ff5bb260df2e"


def _ads(*names: str) -> tuple[Reg, ...]:
    return tuple(Reg(CDM, name, 0, default=1) for name in names)


TWEAKS: tuple[Tweak, ...] = (
    # ── Privacidade ───────────────────────────────────────────────────────────
    Tweak("telemetry", "Desativar telemetria do Windows",
          "Reduz o envio de dados de diagnóstico e para o serviço DiagTrack.",
          PRIVACY, "recomendado", (
              Reg(POLICIES + r"\DataCollection", "AllowTelemetry", 0),
              Reg(HKLM_CV + r"\Policies\DataCollection", "AllowTelemetry", 0),
              Service("DiagTrack", default="auto"),
              Service("dmwappushservice", default="demand"),
          )),
    Tweak("telemetry_tasks", "Desativar tarefas de coleta de dados",
          "Desliga as tarefas agendadas do avaliador de compatibilidade e do programa de experiência.",
          PRIVACY, "recomendado", tuple(Task("\\Microsoft\\Windows\\" + path) for path in (
              r"Application Experience\Microsoft Compatibility Appraiser",
              r"Application Experience\ProgramDataUpdater",
              r"Autochk\Proxy",
              r"Customer Experience Improvement Program\Consolidator",
              r"Customer Experience Improvement Program\UsbCeip",
              r"DiskDiagnostic\Microsoft-Windows-DiskDiagnosticDataCollector",
          ))),
    Tweak("advertising_id", "Desativar ID de publicidade",
          "Impede que apps usem um identificador para mostrar anúncios personalizados.",
          PRIVACY, "recomendado", (
              Reg(HKCU_CV + r"\AdvertisingInfo", "Enabled", 0, default=1),
              Reg(POLICIES + r"\AdvertisingInfo", "DisabledByGroupPolicy", 1),
          )),
    Tweak("tailored", "Desativar experiências personalizadas",
          "A Microsoft deixa de usar seus dados de diagnóstico para sugerir produtos.",
          PRIVACY, "recomendado", (
              Reg(HKCU_CV + r"\Privacy", "TailoredExperiencesWithDiagnosticDataEnabled", 0, default=1),
          )),
    Tweak("activity_history", "Desativar histórico de atividades",
          "Não registra nem envia o histórico de atividades.",
          PRIVACY, "recomendado", tuple(
              Reg(POLICIES + r"\System", name, 0)
              for name in ("EnableActivityFeed", "PublishUserActivities", "UploadUserActivities"))),
    Tweak("feedback", "Não pedir comentários",
          "Remove as janelas pedindo sua opinião sobre o Windows.",
          PRIVACY, "recomendado", (
              Reg(POLICIES + r"\DataCollection", "DoNotShowFeedbackNotifications", 1),
              Reg(r"HKCU\Software\Microsoft\Siuf\Rules", "NumberOfSIUFInPeriod", 0),
          )),
    Tweak("typing_data", "Não coletar digitação e escrita à tinta",
          "Desliga a personalização do dicionário baseada no que você digita.",
          PRIVACY, "opcional", (
              Reg(r"HKCU\Software\Microsoft\InputPersonalization", "RestrictImplicitInkCollection", 1, default=0),
              Reg(r"HKCU\Software\Microsoft\InputPersonalization", "RestrictImplicitTextCollection", 1, default=0),
              Reg(r"HKCU\Software\Microsoft\InputPersonalization\TrainedDataStore", "HarvestContacts", 0, default=1),
              Reg(r"HKCU\Software\Microsoft\Personalization\Settings", "AcceptedPrivacyPolicy", 0, default=1),
          ), profiles=("privacidade",)),
    Tweak("online_speech", "Desativar reconhecimento de voz online",
          "Sua voz não é enviada para a nuvem. O ditado online deixa de funcionar.",
          PRIVACY, "opcional", (
              Reg(r"HKCU\Software\Microsoft\Speech_OneCore\Settings\OnlineSpeechPrivacy", "HasAccepted", 0),
          ), profiles=("privacidade",)),
    Tweak("location", "Bloquear localização",
          "Nega o acesso à localização para todos os aplicativos.",
          PRIVACY, "opcional", (
              Reg(HKLM_CV + r"\CapabilityAccessManager\ConsentStore\location", "Value", "Deny", "sz",
                  default="Allow"),
          ), warning="Clima, mapas e 'Localizar meu dispositivo' deixam de funcionar.",
          profiles=("privacidade",)),
    Tweak("app_tracking", "Não rastrear abertura de programas",
          "O Iniciar deixa de montar a lista de 'mais usados'.",
          PRIVACY, "opcional", (Reg(ADV, "Start_TrackProgs", 0, default=1),),
          profiles=("privacidade",)),
    Tweak("background_apps", "Bloquear apps em segundo plano",
          "Apps da Microsoft Store não rodam quando fechados. Economiza memória e bateria.",
          PRIVACY, "opcional", (Reg(POLICIES + r"\AppPrivacy", "LetAppsRunInBackground", 2),),
          warning="Apps da Store (WhatsApp, e-mail) podem parar de notificar.",
          profiles=("pc_fraco", "privacidade")),

    # ── Anúncios ──────────────────────────────────────────────────────────────
    Tweak("start_suggestions", "Remover sugestões e anúncios do Iniciar",
          "Sem apps 'sugeridos', instalação silenciosa de promoções ou dicas.",
          ADS, "recomendado", _ads(
              "SilentInstalledAppsEnabled", "SystemPaneSuggestionsEnabled", "SubscribedContent-338388Enabled",
              "SubscribedContent-338389Enabled", "SubscribedContent-310093Enabled",
          ) + (Reg(ADV, "Start_IrisRecommendations", 0, default=1),)),
    Tweak("settings_suggestions", "Remover sugestões nas Configurações",
          "Esconde conteúdo promocional e a tela 'vamos terminar de configurar'.",
          ADS, "recomendado", _ads(
              "SubscribedContent-338393Enabled", "SubscribedContent-353694Enabled",
              "SubscribedContent-353696Enabled",
          ) + (Reg(HKCU_CV + r"\UserProfileEngagement", "ScoobeSystemSettingEnabled", 0, default=1),)),
    Tweak("consumer_features", "Bloquear apps promocionais automáticos",
          "Impede o Windows de instalar jogos e apps patrocinados.",
          ADS, "recomendado", (Reg(POLICIES + r"\CloudContent", "DisableWindowsConsumerFeatures", 1),)),
    Tweak("explorer_ads", "Remover propagandas no Explorador",
          "Esconde anúncios do OneDrive e Microsoft 365 nas pastas.",
          ADS, "recomendado", (Reg(ADV, "ShowSyncProviderNotifications", 0, default=1),),
          restart="explorer"),
    Tweak("lockscreen_ads", "Remover dicas da tela de bloqueio",
          "Mantém a imagem, sem textos promocionais.",
          ADS, "recomendado", _ads("RotatingLockScreenOverlayEnabled", "SubscribedContent-338387Enabled")),
    Tweak("bing_search", "Tirar o Bing da pesquisa do Iniciar",
          "A pesquisa mostra só arquivos e programas do PC, mais rápida.",
          ADS, "recomendado", (
              Reg(r"HKCU\Software\Policies\Microsoft\Windows\Explorer", "DisableSearchBoxSuggestions", 1),
              Reg(HKCU_CV + r"\Search", "BingSearchEnabled", 0, default=1),
          ), restart="explorer"),
    Tweak("search_highlights", "Desativar destaques da pesquisa",
          "Sem imagens e notícias dentro da caixa de pesquisa.",
          ADS, "recomendado", (Reg(POLICIES + r"\Windows Search", "EnableDynamicContentInWSB", 0),)),

    # ── IA ────────────────────────────────────────────────────────────────────
    Tweak("recall", "Desativar Windows Recall",
          "Impede o Windows de tirar capturas periódicas da sua tela.",
          AI, "recomendado", (
              Reg(r"HKCU\Software\Policies\Microsoft\Windows\WindowsAI", "DisableAIDataAnalysis", 1),
              Reg(POLICIES + r"\WindowsAI", "DisableAIDataAnalysis", 1),
              Reg(POLICIES + r"\WindowsAI", "AllowRecallEnablement", 0),
          ), min_build=26100),
    Tweak("click_to_do", "Desativar 'Clique para Fazer'",
          "Desliga a análise de IA sobre o que está na tela.",
          AI, "opcional", (Reg(POLICIES + r"\WindowsAI", "DisableClickToDo", 1),),
          profiles=("privacidade",), min_build=26100),
    Tweak("copilot", "Desativar Copilot",
          "Remove o Copilot integrado e o botão da barra de tarefas.",
          AI, "opcional", (
              Reg(r"HKCU\Software\Policies\Microsoft\Windows\WindowsCopilot", "TurnOffWindowsCopilot", 1),
              Reg(ADV, "ShowCopilotButton", 0, default=1),
          ), restart="explorer", profiles=("privacidade", "pc_fraco"), min_build=W11),

    # ── Explorador ────────────────────────────────────────────────────────────
    Tweak("show_extensions", "Mostrar extensões de arquivos",
          "Ajuda a identificar golpes como 'boleto.pdf.exe'.",
          EXPLORER, "recomendado", (Reg(ADV, "HideFileExt", 0, default=1),), restart="explorer"),
    Tweak("show_hidden", "Mostrar arquivos ocultos",
          "Exibe arquivos e pastas ocultos.",
          EXPLORER, "opcional", (Reg(ADV, "Hidden", 1, default=2),), restart="explorer"),
    Tweak("this_pc", "Abrir o Explorador em 'Este Computador'",
          "Em vez do Acesso Rápido / Início.",
          EXPLORER, "opcional", (Reg(ADV, "LaunchTo", 1, default=2),), profiles=("trabalho",)),
    Tweak("classic_menu", "Menu de contexto clássico",
          "Volta o menu completo do botão direito, sem 'Mostrar mais opções'.",
          EXPLORER, "opcional", (
              Reg(r"HKCU\Software\Classes\CLSID\{86ca1aa0-34aa-4e8b-a509-50c905bae2a2}\InprocServer32",
                  "", "", "sz",
                  remove_key=r"HKCU\Software\Classes\CLSID\{86ca1aa0-34aa-4e8b-a509-50c905bae2a2}"),
          ), restart="explorer", profiles=("trabalho",), min_build=W11),
    Tweak("compact_view", "Modo compacto no Explorador",
          "Menos espaço entre os itens.",
          EXPLORER, "opcional", (Reg(ADV, "UseCompactMode", 1, default=0),), restart="explorer",
          min_build=W11),
    Tweak("long_paths", "Permitir caminhos longos",
          "Remove o limite de 260 caracteres para programas compatíveis.",
          EXPLORER, "opcional", (Reg(CONTROL + r"\FileSystem", "LongPathsEnabled", 1, default=0),),
          profiles=("trabalho",)),

    # ── Barra de tarefas ──────────────────────────────────────────────────────
    Tweak("end_task", "'Finalizar tarefa' no botão direito",
          "Fecha programas travados direto pela barra de tarefas.",
          TASKBAR, "recomendado",
          (Reg(ADV + r"\TaskbarDeveloperSettings", "TaskbarEndTask", 1, default=0),), min_build=22621),
    Tweak("widgets", "Desativar Widgets",
          "Remove o painel de notícias e clima, que consome memória.",
          TASKBAR, "opcional", (Reg(r"HKLM\SOFTWARE\Policies\Microsoft\Dsh", "AllowNewsAndInterests", 0),),
          restart="explorer", profiles=("pc_fraco", "gamer"), min_build=W11),
    Tweak("news_interests", "Desativar 'Notícias e interesses'",
          "Remove o widget de notícias do Windows 10.",
          TASKBAR, "opcional", (Reg(POLICIES + r"\Windows Feeds", "EnableFeeds", 0),),
          restart="explorer", profiles=("pc_fraco",), max_build=W11 - 1),
    Tweak("search_box", "Esconder a caixa de pesquisa",
          "Libera espaço na barra. A pesquisa continua na tecla Windows.",
          TASKBAR, "opcional", (Reg(HKCU_CV + r"\Search", "SearchboxTaskbarMode", 0, default=1),),
          restart="explorer"),
    Tweak("task_view", "Esconder botão 'Visão de tarefas'",
          "O atalho Win+Tab continua funcionando.",
          TASKBAR, "opcional", (Reg(ADV, "ShowTaskViewButton", 0, default=1),), restart="explorer"),
    Tweak("chat_icon", "Esconder ícone de Chat",
          "Remove o botão do Teams pessoal.",
          TASKBAR, "opcional", (Reg(ADV, "TaskbarMn", 0, default=1),), restart="explorer",
          min_build=W11, max_build=22630),
    Tweak("taskbar_left", "Alinhar a barra de tarefas à esquerda",
          "Iniciar no canto, como no Windows 10.",
          TASKBAR, "opcional", (Reg(ADV, "TaskbarAl", 0, default=1),), min_build=W11),
    Tweak("more_pins", "Mais itens fixados no Iniciar",
          "Troca espaço de recomendações por atalhos fixados.",
          TASKBAR, "opcional", (Reg(ADV, "Start_Layout", 1, default=0),), restart="explorer",
          min_build=W11),

    # ── Aparência ─────────────────────────────────────────────────────────────
    Tweak("dark_mode", "Tema escuro",
          "Aplica o modo escuro nos apps e no sistema.",
          LOOK, "opcional", (
              Reg(THEMES, "AppsUseLightTheme", 0, default=1),
              Reg(THEMES, "SystemUsesLightTheme", 0, default=1),
          )),
    Tweak("transparency", "Desativar transparências",
          "Alivia a placa de vídeo em computadores modestos.",
          LOOK, "opcional", (Reg(THEMES, "EnableTransparency", 0, default=1),), profiles=("pc_fraco",)),
    Tweak("animations", "Desativar animações",
          "Janelas abrem e minimizam instantaneamente.",
          LOOK, "opcional", (
              Reg(HKCU_CV + r"\Explorer\VisualEffects", "VisualFXSetting", 3, default=0),
              Reg(DESKTOP + r"\WindowMetrics", "MinAnimate", "0", "sz", default="1"),
              Reg(ADV, "TaskbarAnimations", 0, default=1),
          ), restart="logoff", profiles=("pc_fraco",)),
    Tweak("menu_delay", "Menus mais rápidos",
          "Reduz o atraso para abrir submenus de 400 ms para 50 ms.",
          LOOK, "opcional", (Reg(DESKTOP, "MenuShowDelay", "50", "sz", default="400"),),
          restart="logoff", profiles=("pc_fraco",)),
    Tweak("wallpaper_quality", "Papel de parede em qualidade máxima",
          "Impede a compressão JPEG da imagem de fundo.",
          LOOK, "opcional", (Reg(DESKTOP, "JPEGImportQuality", 100),)),

    # ── Desempenho ────────────────────────────────────────────────────────────
    Tweak("startup_delay", "Remover atraso dos programas de inicialização",
          "Os programas que iniciam com o Windows abrem sem a espera artificial.",
          PERF, "recomendado", (Reg(HKCU_CV + r"\Explorer\Serialize", "StartupDelayInMSec", 0),)),
    Tweak("delivery_optimization", "Não compartilhar atualizações (P2P)",
          "Seu PC deixa de enviar atualizações para outros computadores.",
          PERF, "recomendado", (Reg(POLICIES + r"\DeliveryOptimization", "DODownloadMode", 0),)),
    Tweak("sysmain", "Desativar SysMain (Superfetch)",
          "Reduz uso de disco e memória em alguns PCs com SSD.",
          PERF, "avancado", (Service("SysMain", default="auto"),),
          warning="Teste: em muitos PCs o SysMain ajuda. Reverta se os programas demorarem a abrir.",
          requires=("ssd",)),
    Tweak("search_indexing", "Desativar indexação de pesquisa",
          "Para o serviço Windows Search.",
          PERF, "avancado", (Service("WSearch", default="delayed-auto"),),
          warning="A pesquisa de arquivos e do Outlook fica bem mais lenta."),
    Tweak("reserved_storage", "Liberar armazenamento reservado",
          "Devolve alguns GB que o Windows separa para atualizações.",
          PERF, "opcional", (Command(
              "dism /Online /Set-ReservedStorageState /State:Disabled",
              "dism /Online /Set-ReservedStorageState /State:Enabled",
              probe=Reg(HKLM_CV + r"\ReserveManager", "ShippedWithReserves", 0),
          ),), warning="Atualizações grandes podem falhar se o disco estiver cheio."),
    Tweak("last_access", "Não gravar data de último acesso",
          "Menos escritas no disco.",
          PERF, "opcional", (Command(
              "fsutil behavior set disablelastaccess 1",
              "fsutil behavior set disablelastaccess 2",
              probe=Reg(CONTROL + r"\FileSystem", "NtfsDisableLastAccessUpdate", 0x80000001),
          ),), restart="reboot", profiles=("pc_fraco",)),

    # ── Jogos ─────────────────────────────────────────────────────────────────
    Tweak("game_mode", "Ativar Modo de Jogo",
          "Prioriza o jogo e evita reinícios do Windows Update durante a partida.",
          GAMES, "opcional", (Reg(r"HKCU\Software\Microsoft\GameBar", "AutoGameModeEnabled", 1, default=1),),
          profiles=("gamer",)),
    Tweak("game_dvr", "Desativar gravação em segundo plano (Game DVR)",
          "Evita quedas de FPS causadas pela gravação automática.",
          GAMES, "opcional", (
              Reg(r"HKCU\System\GameConfigStore", "GameDVR_Enabled", 0, default=1),
              Reg(HKCU_CV + r"\GameDVR", "AppCaptureEnabled", 0, default=1),
              Reg(POLICIES + r"\GameDVR", "AllowGameDVR", 0),
          ), warning="A gravação pela Xbox Game Bar (Win+Alt+R) deixa de funcionar.",
          profiles=("gamer", "pc_fraco")),
    Tweak("hags", "Agendamento de GPU acelerado por hardware",
          "Pode reduzir a latência em placas de vídeo recentes.",
          GAMES, "opcional", (Reg(CONTROL + r"\GraphicsDrivers", "HwSchMode", 2, default=1),),
          restart="reboot", profiles=("gamer",), min_build=19041),
    Tweak("games_priority", "Prioridade alta para jogos",
          "Ajusta o agendador multimídia em favor dos jogos.",
          GAMES, "opcional", (
              Reg(SYSTEM_PROFILE + r"\Tasks\Games", "GPU Priority", 8, default=8),
              Reg(SYSTEM_PROFILE + r"\Tasks\Games", "Priority", 6, default=2),
              Reg(SYSTEM_PROFILE + r"\Tasks\Games", "Scheduling Category", "High", "sz", default="Medium"),
          ), profiles=("gamer",)),
    Tweak("mouse_accel", "Desativar aceleração do mouse",
          "Movimento 1:1, preferido em jogos de tiro.",
          GAMES, "opcional", (
              Reg(MOUSE, "MouseSpeed", "0", "sz", default="1"),
              Reg(MOUSE, "MouseThreshold1", "0", "sz", default="6"),
              Reg(MOUSE, "MouseThreshold2", "0", "sz", default="10"),
          ), restart="logoff", profiles=("gamer",)),
    Tweak("power_throttling", "Desativar Power Throttling",
          "Processos em segundo plano não têm a CPU limitada.",
          GAMES, "opcional",
          (Reg(CONTROL + r"\Power\PowerThrottling", "PowerThrottlingOff", 1),),
          profiles=("gamer",), requires=("desktop",), restart="reboot"),
    Tweak("vbs", "Desativar Integridade de Memória (VBS)",
          "Ganho de FPS em alguns jogos, principalmente em CPUs mais antigas.",
          GAMES, "avancado", (
              Reg(CONTROL + r"\DeviceGuard", "EnableVirtualizationBasedSecurity", 0),
              Reg(CONTROL + r"\DeviceGuard\Scenarios\HypervisorEnforcedCodeIntegrity", "Enabled", 0),
          ), warning="Reduz a segurança contra drivers maliciosos. Alguns anti-cheats exigem isso ligado.",
          restart="reboot"),

    # ── Edge ──────────────────────────────────────────────────────────────────
    Tweak("edge_background", "Edge fora do segundo plano",
          "Sem inicialização antecipada nem processos depois de fechar.",
          EDGE, "recomendado", (
              Reg(EDGE_POLICY, "BackgroundModeEnabled", 0),
              Reg(EDGE_POLICY, "StartupBoostEnabled", 0),
          )),
    Tweak("edge_clean", "Edge sem barra lateral e promoções",
          "Remove sidebar, compras, recompensas e recomendações.",
          EDGE, "opcional", tuple(Reg(EDGE_POLICY, name, 0) for name in (
              "HubsSidebarEnabled", "EdgeShoppingAssistantEnabled", "ShowRecommendationsEnabled",
              "ShowMicrosoftRewards", "PersonalizationReportingEnabled",
          )), warning="O Edge passa a exibir 'gerenciado pela sua organização'.",
          profiles=("privacidade", "trabalho")),
    Tweak("edge_shortcut", "Edge não criar atalho na área de trabalho",
          "Impede o atalho de voltar após atualizações.",
          EDGE, "opcional",
          (Reg(r"HKLM\SOFTWARE\Policies\Microsoft\EdgeUpdate", "CreateDesktopShortcutDefault", 0),)),

    # ── Serviços ──────────────────────────────────────────────────────────────
    Tweak("rare_services", "Desativar serviços raramente usados",
          "Demonstração de loja, fax, compartilhamento do Media Player e mapas offline.",
          SERVICES, "recomendado", (
              Service("RetailDemo"), Service("Fax"), Service("WMPNetworkSvc"),
              Service("MapsBroker", "demand", default="delayed-auto"),
          )),
    Tweak("remote_registry", "Desativar Registro remoto",
          "Impede que o registro seja alterado pela rede.",
          SERVICES, "recomendado", (Service("RemoteRegistry", default="disabled"),)),
    Tweak("remote_assistance", "Desativar Assistência Remota",
          "Não afeta AnyDesk, TeamViewer ou RustDesk.",
          SERVICES, "opcional", (Reg(CONTROL + r"\Remote Assistance", "fAllowToGetHelp", 0, default=1),),
          profiles=("privacidade",)),
    Tweak("print_spooler", "Desativar serviço de impressão",
          "Útil apenas em PCs que nunca imprimem.",
          SERVICES, "avancado", (Service("Spooler", default="auto"),),
          warning="Impressoras e 'Salvar como PDF' deixam de funcionar.", requires=("no_printer",)),
    Tweak("bluetooth_services", "Desativar serviços de Bluetooth",
          "Útil apenas em PCs sem Bluetooth.",
          SERVICES, "avancado", (Service("bthserv"), Service("BTAGService")),
          warning="Fones, mouses e controles Bluetooth param de funcionar.", requires=("no_bluetooth",)),

    # ── Sistema ───────────────────────────────────────────────────────────────
    Tweak("ultimate_plan", "Plano de energia Desempenho Máximo",
          "CPU sempre pronta, sem economia de energia.",
          SYSTEM, "opcional", (Command(
              f"(powercfg /query {ULTIMATE_GUID} >nul 2>&1 || powercfg /duplicatescheme "
              f"e9a42b02-d5df-448d-aa00-03f14749eb61 {ULTIMATE_GUID}) && powercfg /setactive {ULTIMATE_GUID}",
              f"powercfg /setactive {BALANCED_GUID} && powercfg /delete {ULTIMATE_GUID}",
              probe=Reg(CONTROL + r"\Power\User\PowerSchemes", "ActivePowerScheme", ULTIMATE_GUID, "sz"),
          ),), profiles=("gamer",), requires=("desktop",)),
    Tweak("hibernation", "Desativar hibernação",
          "Libera espaço em disco (hiberfil.sys).",
          SYSTEM, "opcional", (Command(
              "powercfg /hibernate off", "powercfg /hibernate on",
              probe=Reg(CONTROL + r"\Power", "HibernateEnabled", 0),
          ),), warning="Também desliga a Inicialização Rápida.", requires=("desktop",)),
    Tweak("fast_startup", "Desativar Inicialização Rápida",
          "Desligar passa a desligar de verdade. Resolve erros de driver e dual boot.",
          SYSTEM, "opcional",
          (Reg(CONTROL + r"\Session Manager\Power", "HiberbootEnabled", 0, default=1),),
          profiles=("trabalho",)),
    Tweak("no_auto_reboot", "Não reiniciar sozinho para atualizar",
          "O Windows Update espera você sair antes de reiniciar.",
          SYSTEM, "recomendado", (Reg(POLICIES + r"\WindowsUpdate\AU", "NoAutoRebootWithLoggedOnUsers", 1),)),
    Tweak("snipping_key", "PrintScreen abre a Ferramenta de Captura",
          "Recorte de tela direto na tecla PrtSc.",
          SYSTEM, "opcional",
          (Reg(r"HKCU\Control Panel\Keyboard", "PrintScreenKeyForSnippingEnabled", 1, default=0),),
          profiles=("trabalho",)),
    Tweak("sticky_keys", "Desativar atalhos de acessibilidade acidentais",
          "Sem aviso de Teclas de Aderência ao apertar Shift várias vezes.",
          SYSTEM, "opcional", (
              Reg(r"HKCU\Control Panel\Accessibility\StickyKeys", "Flags", "506", "sz", default="510"),
              Reg(r"HKCU\Control Panel\Accessibility\Keyboard Response", "Flags", "122", "sz", default="126"),
              Reg(r"HKCU\Control Panel\Accessibility\ToggleKeys", "Flags", "58", "sz", default="62"),
          ), restart="logoff", profiles=("gamer",)),
)

PROFILES = {
    "recomendado": "Recomendado (seguro)",
    "gamer": "Gamer",
    "privacidade": "Privacidade máxima",
    "pc_fraco": "PC fraco ou antigo",
    "trabalho": "Trabalho / Escritório",
}
