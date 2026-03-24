#!/bin/sh

if [ -z venv ]; then 

    python3.11 -m venv venv        
    pip install build twine

fi 

if [ ! -d "dist" ]; then
    mkdir dist
fi

# curl -fL https://install-cli.jfrog.io | sh

source venv/bin/activate

python -m build

# upload to pypi 
#python -m twine upload --repository pypi dist/*

deactivate
