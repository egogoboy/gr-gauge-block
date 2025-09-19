from setuptools import setup, find_packages

setup(
    name='gr-nmea_parser',
    version='0.1',
    packages=find_packages(),  # ищет пакеты начиная с текущей директории
    install_requires=[
        'pynmea2',
    ],
    author='Egor Sudakov',
    author_email='egor2005sudakov@gmail.com',
    description='GNU Radio Python block для парсинга NMEA сообщений',
)
