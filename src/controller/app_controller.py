import json
import os
from datetime import datetime
from pathlib import Path

import pandas as pd
from PyQt5.QtWidgets import QFileDialog, QMessageBox

from src.engine.excel_reader import ExcelReader
from src.engine.excel_writer import ExcelWriter
from src.engine.matcher import DataMatcher, MatchReport, MatchResult
from src.controller.worker import MatchWorker
from src.ui.main_window import MainWindow


class AppController:

    def __init__(self, window: MainWindow):
        self.window = window
        self.source_path: str | None = None
        self.target_path: str | None = None
        self.source_df: pd.DataFrame | None = None
        self.target_df: pd.DataFrame | None = None
        self.match_report: MatchReport | None = None
        self.worker: MatchWorker | None = None
        self._connect_signals()

    def _connect_signals(self):
        w = self.window
        w.source_browse_btn.clicked.connect(lambda: self._browse_file("source"))
        w.target_browse_btn.clicked.connect(lambda: self._browse_file("target"))
        w.source_drop_group.files_dropped.connect(lambda f: self._load_file(f[0], "source"))
        w.target_drop_group.files_dropped.connect(lambda f: self._load_file(f[0], "target"))
        w.source_sheet_combo.currentTextChanged.connect(lambda s: self._on_sheet_changed("source", s))
        w.target_sheet_combo.currentTextChanged.connect(lambda s: self._on_sheet_changed("target", s))
        w.auto_suggest_btn.clicked.connect(self._auto_suggest_columns)
        w.process_btn.clicked.connect(self._start_processing)
        w.confirm_btn.clicked.connect(self._confirm_apply)
        w.save_btn.clicked.connect(self._save_output)
        w.export_config_btn.clicked.connect(self._export_config)
        w.import_config_btn.clicked.connect(self._import_config)

    def _browse_file(self, role: str):
        path, _ = QFileDialog.getOpenFileName(
            self.window, f"Select {role.title()} Excel File",
            "", "Excel Files (*.xlsx *.xls);;All Files (*)"
        )
        if path:
            self._load_file(path, role)

    def _load_file(self, path: str, role: str):
        try:
            if not ExcelReader.validate_file(path):
                self._show_error(f"Invalid or unsupported file: {path}")
                return

            sheets = ExcelReader.get_sheet_names(path)
            label = getattr(self.window, f"{role}_file_label")
            combo = getattr(self.window, f"{role}_sheet_combo")
            info = getattr(self.window, f"{role}_info_label")

            label.setText(path)
            combo.clear()
            combo.addItems(sheets)

            setattr(self, f"{role}_path", path)

            file_size = os.path.getsize(path) / 1024
            info.setText(f"{len(sheets)} sheet(s) | {file_size:.0f} KB")
            self._log(f"Loaded {role} file: {Path(path).name} ({len(sheets)} sheets)")
            self.window.statusBar().showMessage(f"{role.title()} file loaded")
            self._check_ready()

        except Exception as e:
            self._show_error(f"Error loading file: {e}")

    def _on_sheet_changed(self, role: str, sheet_name: str):
        if not sheet_name:
            return
        path = getattr(self, f"{role}_path")
        if not path:
            return

        try:
            columns = ExcelReader.get_columns(path, sheet_name)
            row_count = ExcelReader.get_row_count(path, sheet_name)

            if role == "source":
                self.window.source_key_combo.clear()
                self.window.source_key_combo.addItems(columns)
                self.window.source_data_combo.clear()
                self.window.source_data_combo.addItems(columns)
                self.source_df = ExcelReader.read_sheet(path, sheet_name)
            else:
                self.window.target_key_combo.clear()
                self.window.target_key_combo.addItems(columns)
                self.window.target_data_combo.clear()
                self.window.target_data_combo.addItems(columns)
                self.target_df = ExcelReader.read_sheet(path, sheet_name)

            info = getattr(self.window, f"{role}_info_label")
            info.setText(info.text() + f" | {row_count} rows | {len(columns)} cols")
            self._log(f"{role.title()} sheet '{sheet_name}': {row_count} rows, {len(columns)} columns")
            self._check_ready()

        except Exception as e:
            self._show_error(f"Error reading sheet: {e}")

    def _auto_suggest_columns(self):
        src_cols = [self.window.source_key_combo.itemText(i)
                    for i in range(self.window.source_key_combo.count())]
        tgt_cols = [self.window.target_key_combo.itemText(i)
                    for i in range(self.window.target_key_combo.count())]

        if not src_cols or not tgt_cols:
            self._show_error("Load both files and select sheets first.")
            return

        suggestions = DataMatcher.suggest_key_columns(src_cols, tgt_cols)
        if suggestions:
            best = suggestions[0]
            src_idx = self.window.source_key_combo.findText(best[0])
            tgt_idx = self.window.target_key_combo.findText(best[1])
            if src_idx >= 0:
                self.window.source_key_combo.setCurrentIndex(src_idx)
            if tgt_idx >= 0:
                self.window.target_key_combo.setCurrentIndex(tgt_idx)
            self._log(f"Auto-suggested: '{best[0]}' <-> '{best[1]}' (score: {best[2]:.0f}%)")
            if len(suggestions) > 1:
                for s in suggestions[1:]:
                    self._log(f"  Also possible: '{s[0]}' <-> '{s[1]}' (score: {s[2]:.0f}%)")
        else:
            self._log("No column suggestions found above threshold.")

    def _check_ready(self):
        ready = (self.source_path and self.target_path and
                 self.window.source_sheet_combo.currentText() and
                 self.window.target_sheet_combo.currentText())
        self.window.process_btn.setEnabled(bool(ready))

    def _start_processing(self):
        if self.source_df is None or self.target_df is None:
            self._show_error("Please load both source and target files first.")
            return

        src_key_col = self.window.source_key_combo.currentText()
        tgt_key_col = self.window.target_key_combo.currentText()
        src_data_col = self.window.source_data_combo.currentText()
        tgt_data_col = self.window.target_data_combo.currentText()

        if not all([src_key_col, tgt_key_col, src_data_col, tgt_data_col]):
            self._show_error("Please select all key and data columns.")
            return

        self.window.clear_logs()
        self.window.show_progress(True)
        self.window.process_btn.setEnabled(False)
        self.window.statusBar().showMessage("Processing...")

        source_keys = self.source_df[src_key_col].reset_index(drop=True)
        target_keys = self.target_df[tgt_key_col].reset_index(drop=True)
        source_data = self.source_df[src_data_col].reset_index(drop=True)
        target_data = self.target_df[tgt_data_col].reset_index(drop=True)

        threshold = self.window.threshold_slider.value() if self.window.fuzzy_check.isChecked() else 101

        self.worker = MatchWorker(source_keys, target_keys, source_data, target_data, threshold)
        self.worker.progress.connect(self.window.set_progress)
        self.worker.log.connect(self._log)
        self.worker.finished.connect(self._on_processing_done)
        self.worker.error.connect(self._on_processing_error)
        self.worker.start()

    def _on_processing_done(self, report: MatchReport):
        self.match_report = report
        self.window.show_progress(False)
        self.window.process_btn.setEnabled(True)
        self.window.confirm_btn.setEnabled(True)
        self.window.save_btn.setEnabled(True)

        dup_set = set(id(d) for d in report.duplicates)
        preview_rows = []
        for m in report.matched:
            preview_rows.append({
                "source_key": m.source_value,
                "target_key": m.target_value or "",
                "match_type": m.match_type.value,
                "score": m.similarity_score,
                "existing_value": m.existing_target_data or "",
                "new_value": m.new_source_data or "",
                "is_duplicate": id(m) in dup_set,
            })
        for u in report.unmatched:
            preview_rows.append({
                "source_key": u.source_value,
                "target_key": "",
                "match_type": u.match_type.value,
                "score": 0,
                "existing_value": "",
                "new_value": u.new_source_data or "",
                "is_duplicate": False,
            })

        self.window.populate_preview(preview_rows)
        self.window.update_stats(
            report.total_source, len(report.matched),
            len(report.unmatched), len(report.duplicates),
            report.match_rate
        )
        self.window.statusBar().showMessage("Processing complete")
        self._log(f"Processing completed at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    def _on_processing_error(self, error_msg: str):
        self.window.show_progress(False)
        self.window.process_btn.setEnabled(True)
        self._show_error(f"Processing error: {error_msg}")
        self._log(f"ERROR: {error_msg}")

    def _confirm_apply(self):
        if not self.match_report or not self.match_report.matched:
            self._show_error("No matched data to apply.")
            return

        reply = QMessageBox.question(
            self.window, "Confirm Changes",
            f"Apply {len(self.match_report.matched)} updates to the target file?\n\n"
            f"Matched: {len(self.match_report.matched)}\n"
            f"Duplicates: {len(self.match_report.duplicates)}\n"
            f"Unmatched: {len(self.match_report.unmatched)}",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply != QMessageBox.Yes:
            return

        try:
            tgt_data_col = self.window.target_data_combo.currentText()
            updates = []
            for m in self.match_report.matched:
                if m.target_index is not None and m.new_source_data is not None:
                    updates.append({
                        'row_index': m.target_index,
                        'new_value': m.new_source_data
                    })

            target_sheet = self.window.target_sheet_combo.currentText()
            ExcelWriter.update_excel(self.target_path, target_sheet, updates, tgt_data_col, tgt_data_col)
            self._log(f"Applied {len(updates)} updates to {Path(self.target_path).name}")
            self.window.statusBar().showMessage(f"Applied {len(updates)} updates")
            QMessageBox.information(self.window, "Success", f"Successfully applied {len(updates)} updates.")
        except Exception as e:
            self._show_error(f"Error applying changes: {e}")

    def _save_output(self):
        if not self.match_report:
            self._show_error("No data to save. Process files first.")
            return

        path, _ = QFileDialog.getSaveFileName(
            self.window, "Save Output",
            f"sync_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
            "Excel Files (*.xlsx)"
        )
        if not path:
            return

        try:
            report_data = []
            for m in self.match_report.matched + self.match_report.unmatched:
                report_data.append({
                    'Source Key': m.source_value,
                    'Target Key': m.target_value or '',
                    'Match Type': m.match_type.value,
                    'Similarity Score': f"{m.similarity_score:.1f}%",
                    'Existing Value': m.existing_target_data or '',
                    'New Value': m.new_source_data or '',
                    'Status': 'Updated' if m.target_index is not None else 'Failed',
                    'Timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                })

            ExcelWriter.export_report(report_data, path)
            self._log(f"Report saved to {path}")
            self.window.statusBar().showMessage("Report saved")
            QMessageBox.information(self.window, "Saved", f"Report saved to:\n{path}")
        except Exception as e:
            self._show_error(f"Error saving report: {e}")

    def _export_config(self):
        path, _ = QFileDialog.getSaveFileName(
            self.window, "Export Configuration", "mapping_config.json",
            "JSON Files (*.json)"
        )
        if not path:
            return

        config = {
            'source_file': self.source_path,
            'target_file': self.target_path,
            'source_sheet': self.window.source_sheet_combo.currentText(),
            'target_sheet': self.window.target_sheet_combo.currentText(),
            'source_key_column': self.window.source_key_combo.currentText(),
            'target_key_column': self.window.target_key_combo.currentText(),
            'source_data_column': self.window.source_data_combo.currentText(),
            'target_data_column': self.window.target_data_combo.currentText(),
            'fuzzy_matching': self.window.fuzzy_check.isChecked(),
            'fuzzy_threshold': self.window.threshold_slider.value(),
        }
        with open(path, 'w') as f:
            json.dump(config, f, indent=2)
        self._log(f"Configuration exported to {path}")

    def _import_config(self):
        path, _ = QFileDialog.getOpenFileName(
            self.window, "Import Configuration", "",
            "JSON Files (*.json)"
        )
        if not path:
            return

        try:
            with open(path, 'r') as f:
                config = json.load(f)

            if config.get('source_file'):
                self._load_file(config['source_file'], 'source')
            if config.get('target_file'):
                self._load_file(config['target_file'], 'target')

            if config.get('source_sheet'):
                idx = self.window.source_sheet_combo.findText(config['source_sheet'])
                if idx >= 0:
                    self.window.source_sheet_combo.setCurrentIndex(idx)
            if config.get('target_sheet'):
                idx = self.window.target_sheet_combo.findText(config['target_sheet'])
                if idx >= 0:
                    self.window.target_sheet_combo.setCurrentIndex(idx)

            def _set_after_load():
                for combo_name, key in [
                    ('source_key_combo', 'source_key_column'),
                    ('target_key_combo', 'target_key_column'),
                    ('source_data_combo', 'source_data_column'),
                    ('target_data_combo', 'target_data_column'),
                ]:
                    combo = getattr(self.window, combo_name)
                    val = config.get(key, '')
                    idx = combo.findText(val)
                    if idx >= 0:
                        combo.setCurrentIndex(idx)

                self.window.fuzzy_check.setChecked(config.get('fuzzy_matching', True))
                self.window.threshold_slider.setValue(config.get('fuzzy_threshold', 75))

            from PyQt5.QtCore import QTimer
            QTimer.singleShot(500, _set_after_load)

            self._log(f"Configuration imported from {path}")
        except Exception as e:
            self._show_error(f"Error importing config: {e}")

    def _log(self, message: str):
        timestamp = datetime.now().strftime('%H:%M:%S')
        self.window.append_log(f"[{timestamp}] {message}")

    def _show_error(self, message: str):
        QMessageBox.critical(self.window, "Error", message)
        self._log(f"ERROR: {message}")
