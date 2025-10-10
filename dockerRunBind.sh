#!/bin/bash
docker run --name automata_learning_container --volume="`pwd`/data:/home/learning/data:Z" --rm -it automata_learning:latest bash
