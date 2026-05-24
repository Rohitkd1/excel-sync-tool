from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGroupBox,
    QPushButton, QComboBox, QLabel, QFileDialog, QTableWidget,
    QTableWidgetItem, QTextEdit, QProgressBar, QSplitter,
    QTabWidget, QLineEdit, QCheckBox, QSlider, QMessageBox,
    QHeaderView, QAbstractItemView, QApplication
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont, QColor, QIcon, QDragEnterEvent, QDropEvent

from src.ui.styles import DARK_THEME, LIGHT_THEME


class DropArea(QGroupBox):
    files_dropped = pyqtSignal(list)

    def __init__(self, title, parent=None):
        super().__init__(title, parent)
        self.setAcceptDrops(True)

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                if url.toLocalFile().lower().endswith(('.xlsx', '.xls')):
                    event.acceptProposedAction()
                    return
        event.ignore()

    def dropEvent(self, event: QDropEvent):
        files = []
        for url in event.mimeData().urls():
            path = url.toLocalFile()
            if path.lower().endswith(('.xlsx', '.xls')):
                files.append(path)
        if files:
            self.files_dropped.emit(files)


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Excel Data Sync Pro")
        self.setMinimumSize(1100, 750)
        self.resize(1280, 850)
        self._dark_mode = True
        self._loaded_files = {}
        self._init_ui()
        self._apply_theme()

    def _init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(16, 12, 16, 12)
        main_layout.setSpacing(8)

        # Header
        header = QHBoxLayout()
        title = QLabel("Excel Data Sync Pro")
        title.setObjectName("titleLabel")
        subtitle = QLabel("Synchronize and match data across Excel files")
        subtitle.setObjectName("subtitleLabel")

        title_block = QVBoxLayout()
        title_block.addWidget(title)
        title_block.addWidget(subtitle)
        header.addLayout(title_block)
        header.addStretch()

        self.theme_btn = QPushButton("Light Mode")
        self.theme_btn.setFixedWidth(110)
        self.theme_btn.clicked.connect(self._toggle_theme)
        header.addWidget(self.theme_btn)

        main_layout.addLayout(header)

        # Splitter: top config + bottom results
        splitter = QSplitter(Qt.Vertical)

        # Top area: file config
        top_widget = QWidget()
        top_layout = QVBoxLayout(top_widget)
        top_layout.setContentsMargins(0, 0, 0, 0)
        top_layout.setSpacing(8)

        # File upload section
        file_section = QHBoxLayout()
        self._build_file_panel(file_section, "source")
        self._build_file_panel(file_section, "target")
        top_layout.addLayout(file_section)

        # Mapping config
        mapping_group = QGroupBox("Mapping Configuration")
        mapping_layout = QHBoxLayout(mapping_group)

        left_map = QVBoxLayout()
        left_map.addWidget(QLabel("Source Key Column:"))
        self.source_key_combo = QComboBox()
        left_map.addWidget(self.source_key_combo)
        left_map.addWidget(QLabel("Source Data Column:"))
        self.source_data_combo = QComboBox()
        left_map.addWidget(self.source_data_combo)
        mapping_layout.addLayout(left_map)

        right_map = QVBoxLayout()
        right_map.addWidget(QLabel("Target Key Column:"))
        self.target_key_combo = QComboBox()
        right_map.addWidget(self.target_key_combo)
        right_map.addWidget(QLabel("Target Data Column (to update):"))
        self.target_data_combo = QComboBox()
        right_map.addWidget(self.target_data_combo)
        mapping_layout.addLayout(right_map)

        opts = QVBoxLayout()
        self.fuzzy_check = QCheckBox("Enable Fuzzy Matching")
        self.fuzzy_check.setChecked(True)
        opts.addWidget(self.fuzzy_check)

        thresh_layout = QHBoxLayout()
        thresh_layout.addWidget(QLabel("Threshold:"))
        self.threshold_slider = QSlider(Qt.Horizontal)
        self.threshold_slider.setRange(50, 100)
        self.threshold_slider.setValue(75)
        self.threshold_label = QLabel("75%")
        self.threshold_slider.valueChanged.connect(
            lambda v: self.threshold_label.setText(f"{v}%"))
        thresh_layout.addWidget(self.threshold_slider)
        thresh_layout.addWidget(self.threshold_label)
        opts.addLayout(thresh_layout)

        self.auto_suggest_btn = QPushButton("Auto-Suggest Columns")
        self.auto_suggest_btn.setFixedHeight(32)
        opts.addWidget(self.auto_suggest_btn)
        mapping_layout.addLayout(opts)

        top_layout.addWidget(mapping_group)

        # Action buttons
        btn_row = QHBoxLayout()
        self.process_btn = QPushButton("Start Processing")
        self.process_btn.setFixedHeight(38)
        self.process_btn.setEnabled(False)
        btn_row.addWidget(self.process_btn)

        self.save_btn = QPushButton("Save Output")
        self.save_btn.setObjectName("successBtn")
        self.save_btn.setFixedHeight(38)
        self.save_btn.setEnabled(False)
        btn_row.addWidget(self.save_btn)

        self.export_config_btn = QPushButton("Export Config")
        self.export_config_btn.setFixedHeight(38)
        btn_row.addWidget(self.export_config_btn)

        self.import_config_btn = QPushButton("Import Config")
        self.import_config_btn.setFixedHeight(38)
        btn_row.addWidget(self.import_config_btn)
        top_layout.addLayout(btn_row)

        splitter.addWidget(top_widget)

        # Bottom area: tabs for preview, logs
        bottom_tabs = QTabWidget()

        # Preview tab
        preview_widget = QWidget()
        preview_layout = QVBoxLayout(preview_widget)
        preview_layout.setContentsMargins(4, 4, 4, 4)

        search_row = QHBoxLayout()
        search_row.addWidget(QLabel("Filter:"))
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search in preview table...")
        self.search_input.textChanged.connect(self._filter_preview)
        search_row.addWidget(self.search_input)

        self.match_filter = QComboBox()
        self.match_filter.addItems(["All", "Matched", "Unmatched", "Duplicates"])
        self.match_filter.currentTextChanged.connect(self._apply_match_filter)
        search_row.addWidget(self.match_filter)
        preview_layout.addLayout(search_row)

        self.preview_table = QTableWidget()
        self.preview_table.setAlternatingRowColors(True)
        self.preview_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.preview_table.horizontalHeader().setStretchLastSection(True)
        self.preview_table.setColumnCount(6)
        self.preview_table.setHorizontalHeaderLabels([
            "Source Key", "Target Key", "Match Type", "Score",
            "Existing Value", "New Value"
        ])
        self.preview_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        preview_layout.addWidget(self.preview_table)

        # Stats row
        stats_row = QHBoxLayout()
        self.stats_label = QLabel("No data processed yet")
        stats_row.addWidget(self.stats_label)
        stats_row.addStretch()
        self.confirm_btn = QPushButton("Confirm & Apply Changes")
        self.confirm_btn.setObjectName("successBtn")
        self.confirm_btn.setEnabled(False)
        stats_row.addWidget(self.confirm_btn)
        preview_layout.addLayout(stats_row)

        bottom_tabs.addTab(preview_widget, "Preview")

        # Logs tab
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        bottom_tabs.addTab(self.log_text, "Logs")

        splitter.addWidget(bottom_tabs)
        splitter.setSizes([350, 400])

        main_layout.addWidget(splitter)

        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(False)
        main_layout.addWidget(self.progress_bar)

        # Status bar
        self.statusBar().showMessage("Ready")

    def _build_file_panel(self, parent_layout, role: str):
        group = DropArea(f"{role.title()} File")
        layout = QVBoxLayout(group)

        browse_row = QHBoxLayout()
        file_label = QLineEdit()
        file_label.setReadOnly(True)
        file_label.setPlaceholderText(f"Select or drop {role} Excel file...")
        browse_row.addWidget(file_label)

        browse_btn = QPushButton("Browse")
        browse_btn.setFixedWidth(80)
        browse_row.addWidget(browse_btn)
        layout.addLayout(browse_row)

        layout.addWidget(QLabel("Sheet:"))
        sheet_combo = QComboBox()
        layout.addWidget(sheet_combo)

        info_label = QLabel("")
        info_label.setObjectName("subtitleLabel")
        layout.addWidget(info_label)

        setattr(self, f"{role}_file_label", file_label)
        setattr(self, f"{role}_browse_btn", browse_btn)
        setattr(self, f"{role}_sheet_combo", sheet_combo)
        setattr(self, f"{role}_info_label", info_label)
        setattr(self, f"{role}_drop_group", group)

        parent_layout.addWidget(group)

    def _toggle_theme(self):
        self._dark_mode = not self._dark_mode
        self._apply_theme()
        self.theme_btn.setText("Light Mode" if self._dark_mode else "Dark Mode")

    def _apply_theme(self):
        self.setStyleSheet(DARK_THEME if self._dark_mode else LIGHT_THEME)

    def _filter_preview(self, text: str):
        text = text.lower()
        for row in range(self.preview_table.rowCount()):
            match = False
            for col in range(self.preview_table.columnCount()):
                item = self.preview_table.item(row, col)
                if item and text in item.text().lower():
                    match = True
                    break
            self.preview_table.setRowHidden(row, not match)

    def _apply_match_filter(self, filter_text: str):
        for row in range(self.preview_table.rowCount()):
            item = self.preview_table.item(row, 2)
            if not item:
                continue
            match_type = item.text()
            if filter_text == "All":
                self.preview_table.setRowHidden(row, False)
            elif filter_text == "Matched":
                self.preview_table.setRowHidden(row, match_type == "No Match")
            elif filter_text == "Unmatched":
                self.preview_table.setRowHidden(row, match_type != "No Match")
            elif filter_text == "Duplicates":
                self.preview_table.setRowHidden(row, "(dup)" not in match_type.lower())

    def populate_preview(self, results: list[dict]):
        self.preview_table.setRowCount(0)
        self.preview_table.setRowCount(len(results))
        match_colors = {
            "Exact Match": QColor("#a6e3a1"),
            "Case-Insensitive Match": QColor("#94e2d5"),
            "Trimmed Match": QColor("#89dceb"),
            "Partial Match": QColor("#f9e2af"),
            "Fuzzy Match": QColor("#fab387"),
            "No Match": QColor("#f38ba8"),
        }
        for row, r in enumerate(results):
            items = [
                r.get("source_key", ""),
                r.get("target_key", ""),
                r.get("match_type", ""),
                f"{r.get('score', 0):.0f}%",
                r.get("existing_value", ""),
                r.get("new_value", ""),
            ]
            is_dup = r.get("is_duplicate", False)
            for col, val in enumerate(items):
                display = str(val)
                if col == 2 and is_dup:
                    display += " (Dup)"
                item = QTableWidgetItem(display)
                item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                if col == 2:
                    base_type = r.get("match_type", "")
                    color = match_colors.get(base_type, QColor("#6c7086"))
                    item.setForeground(color)
                self.preview_table.setItem(row, col, item)

    def append_log(self, message: str):
        self.log_text.append(message)

    def clear_logs(self):
        self.log_text.clear()

    def set_progress(self, value: int):
        self.progress_bar.setValue(value)

    def show_progress(self, visible: bool):
        self.progress_bar.setVisible(visible)
        if visible:
            self.progress_bar.setValue(0)

    def update_stats(self, total: int, matched: int, unmatched: int, duplicates: int, rate: float):
        self.stats_label.setText(
            f"Total: {total}  |  Matched: {matched}  |  "
            f"Unmatched: {unmatched}  |  Duplicates: {duplicates}  |  "
            f"Match Rate: {rate:.1f}%"
        )
