from setuptools import setup, find_packages

setup(
    name='gr-gauge_block',
    version='0.1',
    packages=find_packages(),
    install_requires=[
        'pynmea2',
        'pyserial',
    ],
    author='Egor Sudakov',
    author_email='egor2005sudakov@gmail.com',
    description='GNU Radio Python block приёма, обработки и парсинга NMEA сообщений',
)
