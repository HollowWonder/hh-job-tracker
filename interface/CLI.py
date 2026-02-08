import logging
import argparse
import pandas as pd
from core.APIparser import APIParse
from core.filter import Filter
from core.charts import Charts, CHART_TEMPLATES
from db.sql_handler import DataBaseCore
from config import Project, setup_logger, SETTINGS

pj: Project = Project()
PATHS: dict[str, str] = pj.get_str_paths()
logger: logging.Logger = setup_logger(PATHS.get('logs'), log_name="CLI")

def parse_command(args) -> None:
    """ Run full parsing: API -> JSON -> DATABASE -> GRAPHS """
    parse: APIParse = APIParse(log_path=args.log_path, json_path=args.json_path)
    db: DataBaseCore = DataBaseCore(db_path=args.db_path, log_path=args.log_path, storage_path=args.json_path)
    charts: Charts = Charts(log_path=args.log_path, charts_path=args.charts_path)
    filt: Filter = Filter(db_path=args.db_path, log_path=args.log_path, tmpdb_path=args.tmpdb_path, overview_path=args.op, details_path=args.dp)
    df: pd.DataFrame = filt.get_merge_dataframe()


    parse.run()
    db.convert_data()
    db.converting_currencies()
    for template_name in list(CHART_TEMPLATES.keys()):
        charts.create_chart_from_template(df, template_name=template_name)
    print('Parsing is finish. Data was saved')

def filter_command(args) -> pd.DataFrame:
    """ Command for get filtered dataframe """
    f = Filter(db_path=args.db_path, log_path=args.log_path, tmpdb_path=args.tmpdb_path, overview_path=args.op, details_path=args.dp)
    df = f.get_merge_dataframe()
    if args.sort_by:
        sort_by: str = args.sort_by
    if args.sort_type:
        sort_type: bool = args.sort_type
    
    filltered_df = f.apply_filters(dataframe=df, filters=SETTINGS.get('FILTER'), sort_by=sort_by, sort_type=False)
    f.split_df_merged_to_data(filltered_df)
    print("filltered df was saved in data/tmp/...")

def chart_command(args) -> None:
    charts: Charts = Charts(log_path=args.log_path, charts_path=args.charts_path)
    f = Filter(db_path=args.db_path, log_path=args.log_path, tmpdb_path=args.tmpdb_path, overview_path=args.op, details_path=args.dp)
    df = f.get_merge_dataframe()
    charts.create_chart_from_template(df, template_name=args.template, file_name=args.file_name)
    print(f"graph '{args.template}' was saved in {args.charts_path}")

def main():
    parser: argparse.ArgumentParser = argparse.ArgumentParser( description="Parser of vacancies from hh.ru")
    subparsers = parser.add_subparsers(dest='command', required=True)

    parse_p = subparsers.add_parser('parse', help='run full parsing')
    parse_p.add_argument('--log-path', default=PATHS.get('logs'))
    parse_p.add_argument('--json-path', default=PATHS.get('vacancies'))
    parse_p.add_argument('--tmpdb_path', default=PATHS.get('tmpdb'))
    parse_p.add_argument('--op', default=PATHS.get('overview'))
    parse_p.add_argument('--dp', default=PATHS.get('details'))
    parse_p.add_argument('--db-path', default=PATHS.get('database'))
    parse_p.add_argument('--charts-path', default=PATHS.get('charts'))
    parse_p.set_defaults(func=parse_command)

    filter_p = subparsers.add_parser('filter', help='Apply fillters and snow it ')
    filter_p.add_argument('--db-path', default=PATHS.get('database'))
    filter_p.add_argument('--log-path', default=PATHS.get('logs'))
    filter_p.add_argument('--tmpdb_path', default=PATHS.get('tmpdb'))
    filter_p.add_argument('--op', default=PATHS.get('overview'))
    filter_p.add_argument('--dp', default=PATHS.get('details'))
    filter_p.add_argument('--sort_by', type=str, default='salary_from')
    filter_p.add_argument('--sort_type', type=bool, default=False)
    filter_p.set_defaults(func=filter_command)

    chart_p = subparsers.add_parser('chart', help='Creating graph with template')
    chart_p.add_argument('template', choices=list(CHART_TEMPLATES.keys()))
    chart_p.add_argument('--charts-path', default=PATHS.get('charts'))
    chart_p.add_argument('--tmpdb_path', default=PATHS.get('tmpdb'))
    chart_p.add_argument('--op', default=PATHS.get('overview'))
    chart_p.add_argument('--dp', default=PATHS.get('details'))
    chart_p.add_argument('--db-path', default=PATHS.get('database'))
    chart_p.add_argument('--log-path', default=PATHS.get('logs'))
    chart_p.add_argument('--file-name', default=None)
    chart_p.set_defaults(func=chart_command)

    args = parser.parse_args()
    args.func(args)