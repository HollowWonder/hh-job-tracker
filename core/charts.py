import pandas as pd
import matplotlib.pyplot as plt
import logging
from typing import Optional, Any
from config import setup_logger

class Charts():
    logger: logging.Logger
    charts_path: str

    def __init__(self, log_path: str, charts_path: str) -> None:
        self.logger = setup_logger(log_path, log_name='charts')
        self.charts_path = charts_path
   
    def save_chart(self, file_name: Optional[str]) -> None:
        """saving chart in specific directory

            args:
                - title: name of graph
                - file_name:
                    - None: default file name based on title
                    - str: your file name
            return:
                png graph and its path
        """
        try:
            path: str = f"{self.charts_path}/{file_name}.png"
            plt.savefig(path, dpi=300, bbox_inches='tight')
            plt.close()
            self.logger.debug(f"graph saved, path: {path}")
        except Exception as e:
            self.logger.critical(f'Error in saving graph: {e}')
            raise Exception
    
    @staticmethod
    def customize_chart(title: str, label_x: Optional[str], label_y: Optional[str], grid: bool) -> None:
        """ Basic customization for graphs """
        plt.title(title)
        if label_x is not None:
            plt.xlabel(label_x)
        if label_y is not None:
            plt.ylabel(label_y)
        plt.grid(True)

    def create_df_chart(self, df: pd.DataFrame,
                    main_column: str,
                    chart_type: str,
                    title: str,
                    file_name: Optional[str] = None,
                    secondary_column: Optional[str] = None,
                    label_x: Optional[str] = None,
                    label_y: Optional[str] = None,
                    start_idx: Optional[int] = None,
                    end_idx: Optional[int] = None,
                    grid: bool = True,
                    bins: int = 20,
                    bar_type: Optional[str] = None) -> None:
        """creating one type graph: plot, bar, hist and pie

            args:
                - main_column: name data displayed
                - chart_type: set type for chart (plot, bar, hist, pie)
                - title: set name for graph
            optional args:
                - secondary_column: name data displayed horizontal
                - label_x: set name of the x coordinate
                - label_y: set name of the y coordinate
                - start_idx: set start index for range
                - end_idx: set end ind for range
                - grid: add grid for graph
                - bins: set bins for hist graph
                - bar_type: set bar type, default is vertically, h for horizontal
                - file_name: set name for file with graph
        """
        try:
            if file_name is None:
                    file_name = title
            df_slice: pd.DataFrame = df.iloc[start_idx:end_idx]

            main_arg: pd.Series = df_slice[main_column]
            secondary_arg: pd.Series | pd.Index
            if secondary_column is None:
                secondary_arg = df_slice.index
            else:
                secondary_arg = df_slice[secondary_column]
            
            self.choose_graph(chart_type, main_arg, secondary_arg, bar_type, bins)
            self.logger.debug(f'graph {chart_type} was created')
            self.customize_chart(title, label_x, label_y, grid)
            self.save_chart(file_name)
        except Exception as e:
            self.logger.error(f'Something went wrong in creating graph: {e}')
            raise Exception

    def choose_graph(self, chart_type: str, main_arg: pd.Series, secondary_arg: pd.Series | pd.Index, bar_type: Optional[str], 
    bins: int) -> None:
        """ check and auto creating graph type"""
        match chart_type.lower():
            case "plot": return self.add_df_plot(main_arg, secondary_arg)
            case "bar": return self.add_df_bar(main_arg, bar_type)
            case "hist": return self.add_df_hist(main_arg, bins)
            case "pie": return self.add_df_pie(secondary_arg)
            case default:
                raise ValueError(""" Wrong chart type acceptable type: plot, bar, hist, pie""")

    @staticmethod
    def add_df_plot(main_arg: pd.Series, secondary_arg: pd.Series | pd.Index)-> None:
        """ Creating plot type graph """
        plt.plot(secondary_arg, main_arg, color="blue", marker = "o")

    @staticmethod
    def add_df_bar(main_arg: pd.Series, bar_type: Optional[str])-> None:
        """ Creating bar type graph """
        column_counts = main_arg.value_counts().sort_index()
        if bar_type is None:
            plt.bar(column_counts.index, column_counts.values, color="blue")
        else:
            plt.barh(column_counts.index, column_counts.values, color="blue")

    @staticmethod
    def add_df_hist(main_arg: pd.Series, bins: int)-> None:
        """ Creating hist type graph """
        plt.hist(main_arg, color="blue", bins = bins)

    @staticmethod
    def add_df_pie(main_arg: pd.Series)-> None:
        """ Creating pie type graph """
        column_counts = main_arg.value_counts().sort_index()
        plt.pie(column_counts.values, labels=column_counts.index, autopct='%1.1f%%')
    
    def create_chart_from_template(self, df: pd.DataFrame, template_name: str, file_name: Optional[str] = None) -> None:
        """ Сreating chart using a template """
        template_name_list: list[str] = list(CHART_TEMPLATES.keys())
        if template_name not in template_name_list:
            self.logger.debug(f'Wrong template_name: {template_name}, must be one from {template_name_list}')
            raise ValueError
        params = CHART_TEMPLATES[template_name]
        self.create_df_chart(
            df=df, main_column=params.get("main_column"),
            chart_type=params.get("chart_type", "hist"),
            title=params.get("title", "График"),
            file_name=file_name,
            secondary_column=params.get("secondary_column"),
            label_x=params.get("label_x"),
            label_y=params.get("label_y"),
            grid=params.get("grid", True),
            bins=params.get("bins", 20),
            bar_type=params.get("bar_type")
        )

CHART_TEMPLATES: dict[str, dict[str, Any]] = {
    "salary_distribution": {
        "main_column": "salary_from",
        "chart_type": "hist",
        "title": "Распределение зарплат (от)",
        "label_x": "Зарплата (RUB)",
        "label_y": "Количество вакансий",
        "bins": 30,
        "grid": True
    },
    "schedule_bar": {
        "main_column": "schedule",
        "chart_type": "bar",
        "title": "Распределение по графику работы",
        "label_x": "График",
        "label_y": "Количество вакансий"
    }
}