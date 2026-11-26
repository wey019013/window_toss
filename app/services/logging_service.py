import logging
from logging.handlers import RotatingFileHandler

def configure_logging(directory,enabled=True):
    directory.mkdir(parents=True,exist_ok=True)
    logger=logging.getLogger(); logger.setLevel(logging.INFO if enabled else logging.CRITICAL+1)
    if not logger.handlers:
        handler=RotatingFileHandler(directory/'window-toss.log',maxBytes=1048576,backupCount=3,encoding='utf-8')
        handler.setFormatter(logging.Formatter('%(asctime)s %(levelname)s %(name)s %(message)s'))
        logger.addHandler(handler)
