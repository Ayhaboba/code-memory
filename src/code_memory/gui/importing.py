from PySide6.QtCore import QObject, QThread, Signal
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QLabel,
    QLineEdit,
    QPushButton,
    QTextBrowser,
    QVBoxLayout,
)


class ImportWorker(QObject):
    loaded = Signal(object)
    failed = Signal(str)
    finished = Signal()

    def __init__(self, service, reference):
        super().__init__()
        self.service, self.reference = service, reference

    def run(self):
        try:
            self.loaded.emit(self.service.preview(self.reference))
        except Exception as error:
            self.failed.emit(str(error))
        finally:
            self.finished.emit()


class ProblemDialog(QDialog):
    def __init__(self, problem, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"{problem.external_id}. {problem.title}")
        self.resize(850, 700)
        layout = QVBoxLayout(self)
        label = QLabel(f"{problem.difficulty} · {', '.join(problem.tags)}")
        layout.addWidget(label)
        browser = QTextBrowser()
        browser.setOpenExternalLinks(False)
        browser.setOpenLinks(False)
        browser.setHtml(problem.statement_html)
        layout.addWidget(browser, 1)
        template = QTextBrowser()
        template.setPlainText(problem.python_template)
        template.setMaximumHeight(180)
        layout.addWidget(QLabel("Python-шаблон — не готовое решение"))
        layout.addWidget(template)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)


class ImportDialog(QDialog):
    saved = Signal(int)

    def __init__(self, service, parent=None):
        super().__init__(parent)
        self.service = service
        self.thread = None
        self.worker = None
        self.setWindowTitle("Импорт LeetCode")
        self.resize(650, 180)
        self.reference = QLineEdit("https://leetcode.com/problems/two-sum/")
        self.status = QLabel("Ссылка или slug задачи")
        self.load_button = QPushButton("ЗАГРУЗИТЬ")
        self.load_button.clicked.connect(self.load)
        layout = QVBoxLayout(self)
        for widget in (self.reference, self.status, self.load_button):
            layout.addWidget(widget)

    def load(self):
        if self.thread and self.thread.isRunning():
            return
        self.load_button.setEnabled(False)
        self.status.setText("Загрузка…")
        self.thread = QThread(self)
        self.worker = ImportWorker(self.service, self.reference.text())
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.run)
        self.worker.loaded.connect(self.preview)
        self.worker.failed.connect(self.error)
        self.worker.finished.connect(self.thread.quit)
        self.worker.finished.connect(self.worker.deleteLater)
        self.thread.finished.connect(self.ready)
        self.thread.start()

    def ready(self):
        self.load_button.setEnabled(True)

    def error(self, message):
        self.status.setText(message)

    def preview(self, problem):
        self.status.setText(f"Загружено: {problem.title}")
        dialog = ProblemDialog(problem, self)
        if dialog.exec() == QDialog.Accepted:
            try:
                id = self.service.save(problem)
                self.status.setText("Сохранено в библиотеку")
                self.saved.emit(id)
            except Exception as error:
                self.error(str(error))

    def reject(self):
        if self.thread and self.thread.isRunning():
            self.status.setText("Дождитесь завершения загрузки")
            return
        super().reject()

    def closeEvent(self, event):
        if self.thread and self.thread.isRunning():
            event.ignore()
            return
        super().closeEvent(event)
