from PyQt5.QtCore import QThread, pyqtSignal
import pandas as pd

from src.engine.matcher import DataMatcher, MatchReport


class MatchWorker(QThread):
    progress = pyqtSignal(int)
    finished = pyqtSignal(object)
    error = pyqtSignal(str)
    log = pyqtSignal(str)

    def __init__(self, source_keys: pd.Series, target_keys: pd.Series,
                 source_data: pd.Series, target_data: pd.Series,
                 fuzzy_threshold: float = 75.0):
        super().__init__()
        self.source_keys = source_keys
        self.target_keys = target_keys
        self.source_data = source_data
        self.target_data = target_data
        self.fuzzy_threshold = fuzzy_threshold

    def run(self):
        try:
            self.log.emit("Starting matching process...")
            self.progress.emit(10)

            matcher = DataMatcher(fuzzy_threshold=self.fuzzy_threshold)
            self.log.emit(f"Source records: {len(self.source_keys)}")
            self.log.emit(f"Target records: {len(self.target_keys)}")
            self.log.emit(f"Fuzzy threshold: {self.fuzzy_threshold}%")
            self.progress.emit(30)

            report = matcher.find_matches(
                self.source_keys, self.target_keys,
                self.source_data, self.target_data
            )
            self.progress.emit(90)

            self.log.emit(f"Matched: {len(report.matched)}")
            self.log.emit(f"Unmatched: {len(report.unmatched)}")
            self.log.emit(f"Duplicates: {len(report.duplicates)}")
            self.log.emit(f"Match rate: {report.match_rate:.1f}%")
            self.progress.emit(100)

            self.finished.emit(report)
        except Exception as e:
            self.error.emit(str(e))
