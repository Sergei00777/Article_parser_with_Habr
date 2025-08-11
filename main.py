import sys
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QListWidget, QListWidgetItem,
    QSpinBox, QCheckBox, QMessageBox, QFrame, QProgressBar
)
from PyQt5.QtCore import Qt, QUrl, QTimer
from PyQt5.QtGui import QDesktopServices, QFont, QPalette, QColor, QIcon


class HabrParser(QMainWindow):
    def __init__(self):
        super().__init__()
        self.init_ui()
        self.setup_styles()

    def init_ui(self):
        self.setWindowTitle("Modern Habr Parser")
        self.setWindowIcon(QIcon.fromTheme('internet-web-browser'))
        self.setGeometry(100, 100, 900, 700)

        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # Main layout
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(15)

        # Header
        header = QLabel("Парсер статей с Habr")
        header.setFont(QFont('Arial', 16, QFont.Bold))
        header.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(header)

        # Search panel
        search_panel = QFrame()
        search_panel.setFrameShape(QFrame.StyledPanel)
        panel_layout = QVBoxLayout(search_panel)
        panel_layout.setContentsMargins(15, 15, 15, 15)

        # Keywords
        keywords_layout = QHBoxLayout()
        keywords_layout.addWidget(QLabel("Ключевые слова:"))
        self.keywords_input = QLineEdit("python, web, дизайн")
        self.keywords_input.setPlaceholderText("Введите ключевые слова через запятую")
        keywords_layout.addWidget(self.keywords_input)
        panel_layout.addLayout(keywords_layout)

        # Settings
        settings_layout = QHBoxLayout()

        # Pages
        pages_layout = QVBoxLayout()
        pages_layout.addWidget(QLabel("Страницы:"))
        self.pages_spin = QSpinBox()
        self.pages_spin.setRange(1, 10)
        self.pages_spin.setValue(3)
        pages_layout.addWidget(self.pages_spin)
        settings_layout.addLayout(pages_layout)

        # Deep search
        self.deep_search_check = QCheckBox("Глубокий поиск")
        self.deep_search_check.setToolTip("Искать в полном тексте статей")
        settings_layout.addWidget(self.deep_search_check)

        # Search button
        self.search_btn = QPushButton("Найти статьи")
        self.search_btn.clicked.connect(self.start_search)
        settings_layout.addWidget(self.search_btn)

        panel_layout.addLayout(settings_layout)
        main_layout.addWidget(search_panel)

        # Progress bar
        self.progress = QProgressBar()
        self.progress.setVisible(False)
        main_layout.addWidget(self.progress)

        # Results
        results_frame = QFrame()
        results_frame.setFrameShape(QFrame.StyledPanel)
        results_layout = QVBoxLayout(results_frame)
        results_layout.setContentsMargins(10, 10, 10, 10)

        self.results_list = QListWidget()
        self.results_list.setAlternatingRowColors(True)
        self.results_list.itemDoubleClicked.connect(self.open_article)
        results_layout.addWidget(self.results_list)

        # Status bar
        self.status_bar = QLabel("Готов к работе")
        self.status_bar.setAlignment(Qt.AlignRight)
        results_layout.addWidget(self.status_bar)

        main_layout.addWidget(results_frame)

    def setup_styles(self):
        # Modern dark theme
        palette = QPalette()
        palette.setColor(QPalette.Window, QColor(53, 53, 53))
        palette.setColor(QPalette.WindowText, Qt.white)
        palette.setColor(QPalette.Base, QColor(35, 35, 35))
        palette.setColor(QPalette.AlternateBase, QColor(53, 53, 53))
        palette.setColor(QPalette.ToolTipBase, Qt.white)
        palette.setColor(QPalette.ToolTipText, Qt.white)
        palette.setColor(QPalette.Text, Qt.white)
        palette.setColor(QPalette.Button, QColor(53, 53, 53))
        palette.setColor(QPalette.ButtonText, Qt.white)
        palette.setColor(QPalette.Highlight, QColor(142, 45, 197))
        palette.setColor(QPalette.HighlightedText, Qt.white)
        self.setPalette(palette)

        # Custom styles
        self.setStyleSheet("""
            QPushButton {
                background-color: #6e3b9c;
                color: #f8f9fa;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                min-width: 100px;
            }
            QPushButton:hover {
                background-color: #8e5cb5;
            }
            QPushButton:pressed {
                background-color: #4d2a6e;
            }
            QListWidget {
                background-color: #424242;
                border: 1px solid #555;
                border-radius: 4px;
            }
            QListWidget::item {
                padding: 8px;
                border-bottom: 1px solid #555;
            }
            QListWidget::item:alternate {
                background-color: #3a3a3a;
            }
            QListWidget::item:hover {
                background-color: #555;
            }
            QLineEdit, QSpinBox {
                background-color: #a2d9f5;
                border: 1px solid #555;
                border-radius: 4px;
                padding: 5px;
            }
            QFrame {
                background-color: #e0e0e0;
                border-radius: 6px;
            }
            QLabel {
                color: black;
                font-size: 24px;
                font-weight: bold;
            }
            QProgressBar {
                border: 1px solid #555;
                border-radius: 4px;
                text-align: center;
            }
            QProgressBar::chunk {
                background-color: #6e3b9c;
            }
        """)

    def start_search(self):
        self.results_list.clear()
        keywords = [kw.strip().lower() for kw in self.keywords_input.text().split(',') if kw.strip()]

        if not keywords:
            QMessageBox.warning(self, "Ошибка", "Введите хотя бы одно ключевое слово!")
            return

        self.search_articles(keywords, self.pages_spin.value(), self.deep_search_check.isChecked())

    def search_articles(self, keywords, pages, deep_search):
        self.progress.setVisible(True)
        self.progress.setRange(0, pages)
        self.progress.setValue(0)
        self.status_bar.setText("Начинаем поиск...")
        QApplication.processEvents()

        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept-Language': 'ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7'
            }

            found_count = 0

            for page in range(1, pages + 1):
                self.progress.setValue(page)
                self.status_bar.setText(f"Обрабатывается страница {page} из {pages}...")
                QApplication.processEvents()

                url = f"https://habr.com/ru/articles/page{page}/" if page > 1 else "https://habr.com/ru/articles/"

                try:
                    response = requests.get(url, headers=headers, timeout=10)
                    response.raise_for_status()

                    soup = BeautifulSoup(response.text, 'html.parser')
                    articles = soup.find_all('article', class_='tm-articles-list__item')

                    for article in articles:
                        try:
                            title_elem = article.find('h2', class_='tm-title')
                            if not title_elem:
                                continue

                            title = title_elem.text.strip()
                            link = urljoin('https://habr.com', title_elem.find('a')['href'])

                            time_elem = article.find('time')
                            date = time_elem['datetime'][:10] if time_elem else '--'

                            preview_text = article.find('div', class_='article-formatted-body').get_text(' ',
                                                                                                         strip=True).lower() if article.find(
                                'div', class_='article-formatted-body') else ""
                            hubs_text = ' '.join([hub.text.lower() for hub in
                                                  article.find_all('a', class_='tm-article-snippet__hubs-item-link')])

                            search_text = f"{title.lower()} {preview_text} {hubs_text}"

                            if deep_search:
                                try:
                                    article_resp = requests.get(link, headers=headers, timeout=15)
                                    article_soup = BeautifulSoup(article_resp.text, 'html.parser')
                                    full_text = article_soup.find('div', class_='tm-article-body').get_text(' ',
                                                                                                            strip=True).lower()
                                    search_text += f" {full_text}"
                                except Exception as e:
                                    print(f"Ошибка глубокого поиска: {e}")

                            if any(keyword in search_text for keyword in keywords):
                                views = article.find('span',
                                                     class_='tm-icon-counter__value').text.strip() if article.find(
                                    'span', class_='tm-icon-counter__value') else "N/A"
                                item_text = f"[{date}] {title} (👁{views})"

                                item = QListWidgetItem(item_text)
                                item.setData(Qt.UserRole, link)
                                self.results_list.addItem(item)
                                found_count += 1

                        except Exception as e:
                            print(f"Ошибка обработки статьи: {e}")
                            continue

                except requests.exceptions.RequestException as e:
                    print(f"Ошибка страницы {page}: {e}")
                    continue

            self.status_bar.setText(f"Поиск завершен. Найдено статей: {found_count}")

        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Произошла ошибка:\n{str(e)}")
            self.status_bar.setText("Ошибка при выполнении поиска")

        finally:
            self.progress.setVisible(False)

    def open_article(self, item):
        QDesktopServices.openUrl(QUrl(item.data(Qt.UserRole)))


if __name__ == "__main__":
    app = QApplication(sys.argv)

    # Установка стиля Fusion для всех платформ
    app.setStyle('Fusion')

    # Настройка шрифта по умолчанию
    font = QFont()
    font.setFamily("Segoe UI")
    font.setPointSize(10)
    app.setFont(font)

    # Создание и отображение главного окна
    parser = HabrParser()
    parser.show()

    # Проверка ошибок
    try:
        sys.exit(app.exec_())
    except Exception as e:
        print(f"Произошла ошибка: {e}")