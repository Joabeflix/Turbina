"""Registro das páginas: (id, título no menu, ícone Segoe Fluent, classe)."""

from .about import AboutPage
from .apps import AppsPage
from .cleanup import CleanupPage
from .debloat import DebloatPage
from .history import HistoryPage
from .home import HomePage
from .licenses import LicensesPage
from .network import NetworkPage
from .office import OfficePage
from .scripts import ScriptsPage
from .startup import StartupPage
from .tools import ToolsPage
from .tweaks import TweaksPage

PAGES = (
    ("home", "Visão geral", "\uE80F", HomePage),
    ("tweaks", "Otimizações", "\uE945", TweaksPage),
    ("apps", "Programas", "\uE896", AppsPage),
    ("office", "Pacote Office", "\uE8A5", OfficePage),
    ("debloat", "Bloatware", "\uE74D", DebloatPage),
    ("cleanup", "Limpeza", "\uEA99", CleanupPage),
    ("startup", "Inicialização", "\uE768", StartupPage),
    ("network", "Rede e DNS", "\uE774", NetworkPage),
    ("tools", "Ferramentas", "\uE90F", ToolsPage),
    ("licenses", "Licenças", "\uE8D7", LicensesPage),
    ("scripts", "Meus scripts", "\uE943", ScriptsPage),
    ("history", "Histórico", "\uE81C", HistoryPage),
    ("about", "Sobre", "\uE946", AboutPage),
)
