# Core
from cybersf.core.menu import tools_cli

from .photon import photon
from .xsstrike import xsstrike

from .crawlbox import crawlbox
__tools__ = [xsstrike, photon, crawlbox]



def cli():
    tools_cli(__name__, __tools__)
