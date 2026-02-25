from interface.CLI import main
from config import Project, setup_logger

pj: Project = Project()
PATHS: dict[str, str] = pj.get_str_paths()

loggers: list = ['filter', 'database', 'charts', 'API']
for log_name in loggers:
    setup_logger(file_path=PATHS.get('logs'), log_name= log_name, file_name=log_name)

main()
