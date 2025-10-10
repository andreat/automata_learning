#!/bin/bash
docker build --build-arg USERID=$(id -u) -t automata_learning:latest -f Dockerfile .
