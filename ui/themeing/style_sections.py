from ui.assets.font_manager import FontManager

from .theme import FONT_SIZES as fs
from .theme import THEMES


def global_styles(t):
    return f"""
        QWidget {{
            background-color: {t["background"]};
            color: {t["text"]};
            font-family: {FontManager.font_stack()};
            font-size: {fs["body"]}px;
        }}
    """


def text_styles(t):
    return f"""
        #headerTitle {{
            font-size: {fs["title"]}px;
            font-weight: 800;
            color: {t["text"]};
            letter-spacing: 0;
        }}

        #headerSubtitle {{
            font-size: {fs["subtitle"]}px;
            color: {t["text_muted"]};
            font-weight: 500;
            margin-bottom: 6px;
        }}

        #formLabel {{
            font-size: {fs["label"]}px;
            font-weight: 700;
            color: {t["text_soft"]};
            letter-spacing: 0.6px;
            background: transparent;
        }}

        #helperText {{
            font-size: {fs["helper"]}px;
            color: {t["text_muted"]};
            font-weight: 500;
            margin-top: 2px;
            background: transparent;
        }}

        #errorText {{
            font-size: {fs["helper"]}px;
            color: {t["danger"]};
            background: transparent;
            margin-top: 0px;
        }}

        #emptyStateTitle {{
            font-size: 14px;
            font-weight: 700;
            color: {t["text_secondary"]};
            background: transparent;
        }}

        #emptyStateHint {{
            font-size: 12px;
            color: {t["text_muted"]};
            background: transparent;
        }}
    """


def container_styles(t):
    return f"""
        #modernCard {{
            background-color: {t["surface"]};
            border: 1px solid {t["border"]};
            border-radius: 10px;
        }}

        #heroInputBox {{
            background-color: {t["surface"]};
            border: 1px solid {t["border"]};
            border-radius: 10px;
        }}

        #activityPanel {{
            background-color: {t["surface"]};
            border: 1px solid {t["border"]};
            border-radius: 10px;
        }}

        #activityTabBar {{
            background: transparent;
            border: none;
            border-bottom: 1px solid {t["border"]};
        }}

        #downloadRow {{
            background-color: {t["surface_elevated"]};
            border: 1px solid {t["border"]};
            border-radius: 8px;
        }}

        #downloadRow:hover {{
            background-color: {t["surface_hover"]};
            border-color: {t["border_hover"]};
        }}

        #rowTitle {{
            font-size: 13px;
            font-weight: 700;
            color: {t["text"]};
            background: transparent;
        }}

        #rowMeta {{
            font-size: 11.5px;
            font-weight: 500;
            color: {t["text_muted"]};
            background: transparent;
        }}

        #rowMetaError {{
            font-size: 11.5px;
            font-weight: 500;
            color: {t["danger"]};
            background: transparent;
        }}

        #rowBadge {{
            font-size: 10.5px;
            font-weight: 700;
            color: {t["text_soft"]};
            background-color: {t["surface"]};
            border: 1px solid {t["border"]};
            border-radius: 4px;
            padding: 1px 6px;
        }}

        #statusBar {{
            background-color: {t["background_dark"]};
            border-top: 1px solid {t["border"]};
            min-height: 30px;
        }}

        #statusBarText {{
            font-size: 12px;
            font-weight: 600;
            color: {t["text_soft"]};
            background: transparent;
        }}

        #footerText {{
            color: {t["text_muted"]};
            font-family: {FontManager.mono_stack()};
            font-size: 11px;
            background: transparent;
        }}

        #detailLabel {{
            color: {t["text_muted"]};
            font-size: {fs["status"]}px;
            font-weight: 500;
        }}
    """


def input_styles(t):
    return f"""
        QLineEdit {{
            background-color: {t["surface"]};
            border: 1px solid {t["border"]};
            border-radius: 8px;
            padding: 8px 12px;
            color: {t["text"]};
            font-size: 13px;
            font-weight: 500;
            selection-background-color: {t["accent"]};
            selection-color: {t["text_button"]};
        }}

        QLineEdit:focus {{
            border: 1px solid {t["accent"]};
            background-color: {t["surface_focus"]};
        }}

        QLineEdit:disabled {{
            color: {t["text_muted"]};
            background-color: {t["surface_elevated"]};
            border-color: {t["border"]};
        }}

        #heroUrlInput {{
            background: transparent;
            border: none;
            padding: 8px 6px;
            font-size: 13.5px;
            font-weight: 500;
            color: {t["text"]};
        }}

        #heroUrlInput:focus {{
            background: transparent;
            border: none;
        }}

        #pathDisplay {{
            background-color: {t["surface"]};
            color: {t["text_muted"]};
            border-color: {t["border"]};
        }}
    """


def button_styles(t):
    return f"""
        #primaryButton {{
            background-color: {t["accent"]};
            border: none;
            border-radius: 7px;
            padding: 0px 20px;
            color: {t["text_button"]};
            font-weight: 700;
            font-size: 13.5px;
            min-width: 84px;
        }}

        #primaryButton:hover {{ background-color: {t["accent_hover"]}; }}
        #primaryButton:pressed {{ background-color: {t["accent_pressed"]}; }}

        #primaryButton:disabled {{
            background-color: {t["surface_elevated"]};
            color: {t["text_muted"]};
            border: 1px solid {t["border"]};
        }}

        #secondaryButton {{
            background-color: {t["surface_elevated"]};
            border: 1px solid {t["border"]};
            border-radius: 7px;
            padding: 0px 12px;
            color: {t["text_secondary"]};
            font-size: 12.5px;
            font-weight: 600;
        }}

        #secondaryButton:hover {{
            background-color: {t["surface_hover"]};
            border-color: {t["border_hover"]};
            color: {t["text"]};
        }}

        #iconButton {{
            background-color: {t["surface_elevated"]};
            border: 1px solid {t["border"]};
            border-radius: 7px;
            padding: 0px;
            color: {t["text_secondary"]};
            font-size: 14px;
        }}

        #iconButton:hover {{
            background-color: {t["surface_hover"]};
            border-color: {t["border_hover"]};
            color: {t["text"]};
        }}

        #igPillButton {{
            background-color: {t["surface_elevated"]};
            border: 1px solid {t["border"]};
            border-radius: 7px;
            padding: 0px 12px;
            color: {t["text_secondary"]};
            font-size: 12px;
            font-weight: 600;
        }}

        #igPillButton:hover {{
            background-color: {t["surface_hover"]};
            border-color: {t["border_hover"]};
            color: {t["text"]};
        }}

        #igPillButton[connected="true"] {{
            border-color: {t["success"]};
            color: {t["text"]};
        }}

        #toolbarChip {{
            background-color: {t["surface"]};
            border: 1px solid {t["border"]};
            border-radius: 7px;
            padding: 0px 10px;
            color: {t["text_secondary"]};
            font-size: 12px;
            font-weight: 600;
        }}

        #toolbarChip:hover {{
            background-color: {t["surface_hover"]};
            border-color: {t["border_hover"]};
            color: {t["text"]};
        }}

        #toolbarChip[active="true"] {{
            background-color: {t["surface_focus"]};
            border-color: {t["accent"]};
            color: {t["text"]};
        }}

        #toolbarChip:disabled {{
            color: {t["text_muted"]};
            background-color: {t["surface_elevated"]};
        }}

        #rowIconButton {{
            background: transparent;
            border: 1px solid transparent;
            border-radius: 6px;
            padding: 0px;
            color: {t["text_muted"]};
            font-size: 14px;
            font-weight: 700;
        }}

        #rowIconButton:hover {{
            background-color: {t["surface"]};
            border-color: {t["border_hover"]};
            color: {t["text"]};
        }}

        #rowDangerIconButton {{
            background: transparent;
            border: 1px solid transparent;
            border-radius: 6px;
            padding: 0px;
            color: {t["text_muted"]};
            font-size: 12px;
            font-weight: 700;
        }}

        #rowDangerIconButton:hover {{
            background-color: rgba(240, 82, 106, 0.14);
            border-color: {t["danger"]};
            color: {t["danger"]};
        }}

        QPushButton#activityTab {{
            background: transparent;
            border: none;
            border-bottom: 2px solid transparent;
            padding: 10px 4px 8px 4px;
            color: {t["text_muted"]};
            font-size: 12.5px;
            font-weight: 600;
        }}

        QPushButton#activityTab:hover {{
            color: {t["text_secondary"]};
        }}

        QPushButton#activityTab[active="true"] {{
            color: {t["text"]};
            border-bottom: 2px solid {t["accent"]};
        }}

        #dangerButton {{
            background-color: {t["surface_elevated"]};
            border: 1px solid {t["danger"]};
            border-radius: 7px;
            padding: 0px 14px;
            color: {t["danger"]};
            font-weight: 700;
            font-size: 12.5px;
        }}

        #dangerButton:hover {{ background-color: rgba(240, 82, 106, 0.12); }}

        #linkButton {{
            background: transparent;
            border: none;
            color: {t["text_muted"]};
            font-size: 12px;
            font-weight: 600;
            padding: 4px 8px;
        }}

        #linkButton:hover {{ color: {t["text"]}; }}
    """


def control_styles(t):
    return f"""
        #segmentControl {{
            background-color: {t["surface"]};
            border: 1px solid {t["border"]};
            border-radius: 7px;
        }}

        #segmentControl QPushButton {{
            background-color: transparent;
            border: none;
            border-radius: 5px;
            padding: 4px 12px;
            color: {t["text_muted"]};
            font-size: 12px;
            font-weight: 600;
            min-width: 56px;
        }}

        #segmentControl QPushButton:hover {{
            color: {t["text_secondary"]};
            background-color: {t["surface_hover"]};
        }}

        #segmentControl QPushButton[active="true"] {{
            background-color: {t["accent"]};
            color: {t["text_button"]};
            font-weight: 700;
        }}

        QProgressBar {{
            background-color: {t["border"]};
            border: none;
            border-radius: 2px;
            height: 4px;
        }}

        QProgressBar::chunk {{
            background-color: {t["accent"]};
            border-radius: 2px;
        }}
    """


def scrollbar_styles(t):
    return f"""
        QScrollArea#appScroll {{
            background: transparent;
            border: none;
        }}

        QScrollArea#appScroll > QWidget > QWidget#scrollContent {{
            background: transparent;
        }}

        QScrollBar:vertical {{
            background: transparent;
            width: 12px;
            margin: 10px 3px 10px 3px;
        }}

        QScrollBar::handle:vertical {{
            background: {t["border_hover"]};
            border: 2px solid {t["background"]};
            border-radius: 6px;
            min-height: 34px;
        }}

        QScrollBar::handle:vertical:hover {{
            background: {t["accent_pressed"]};
        }}

        QScrollBar::handle:vertical:pressed {{
            background: {t["accent"]};
        }}

        QScrollBar::add-line:vertical,
        QScrollBar::sub-line:vertical {{
            height: 0px;
            background: transparent;
        }}

        QScrollBar::add-page:vertical,
        QScrollBar::sub-page:vertical {{
            background: transparent;
        }}

        QScrollBar:horizontal {{
            background: transparent;
            height: 12px;
            margin: 3px 10px 3px 10px;
        }}

        QScrollBar::handle:horizontal {{
            background: {t["border_hover"]};
            border: 2px solid {t["background"]};
            border-radius: 6px;
            min-width: 34px;
        }}

        QScrollBar::handle:horizontal:hover {{
            background: {t["accent_pressed"]};
        }}

        QScrollBar::add-line:horizontal,
        QScrollBar::sub-line:horizontal {{
            width: 0px;
            background: transparent;
        }}

        QScrollBar::add-page:horizontal,
        QScrollBar::sub-page:horizontal {{
            background: transparent;
        }}
    """


def compact_bubble_styles(t):
    # Kompakt mod bubble'i icin ayri, kucuk bir stylesheet. main_stylesheet()'e
    # KATILMAZ: main_stylesheet global_styles() ile TUM QWidget'lara opak
    # background-color veriyor, bu da bubble'in WA_TranslucentBackground'ini
    # (yuvarlak/hap sekli) bozup koseleri kare gosterirdi.
    # NOT: #compactBubbleFrame'e background-color/border-radius QSS'i VERILMEZ.
    # Ust-duzey frameless+WA_TranslucentBackground pencerede QSS arkaplan
    # doldurma, animasyonlu resize sonrasi yeni genisleyen alani boyamiyor
    # (Qt/QSS arkaplan onbellegi eski boyuta kilitleniyor, sag taraf seffaf
    # kaliyor). Bu yuzden yuvarlak/hap sekli dolgusu compact_bubble.py'de
    # paintEvent() ile elle QPainter ile cizilir (her resize'da yeniden boyanir).
    return f"""
        #compactBubbleIcon {{
            background: transparent;
        }}

        #compactUrlInput {{
            background: transparent;
            border: none;
            padding: 0px 6px 0px 2px;
            color: {t["text_button"]};
            font-weight: 600;
            selection-background-color: rgba(255, 255, 255, 80);
        }}

        #compactActionButton {{
            background: transparent;
            border: none;
            border-radius: 14px;
            color: {t["text_button"]};
            font-size: 13px;
            font-weight: 700;
            padding: 0px;
        }}

        #compactActionButton:hover {{
            background-color: rgba(0, 0, 0, 32);
        }}
    """


def main_stylesheet(theme_name: str = "dark"):
    t = THEMES.get(theme_name, THEMES["dark"])
    return "\n".join([
        global_styles(t),
        text_styles(t),
        container_styles(t),
        input_styles(t),
        button_styles(t),
        control_styles(t),
        scrollbar_styles(t),
    ])
