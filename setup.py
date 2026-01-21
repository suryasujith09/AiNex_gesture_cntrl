from distutils.core import setup
from catkin_pkg.python_setup import generate_distutils_setup

d = generate_distutils_setup(
    packages=['humanoid_mimic'],
    package_dir={'': 'src'}
)

setup(**d)
