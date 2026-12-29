from .style_sections import main_stylesheet


class StyleManager:
    @staticmethod
    def get_main_stylesheet(theme_name: str = "dark"):
        return main_stylesheet(theme_name)
