#!/bin/sh
# Starts the server in this folder. README.txt says the rest.
cd "$(dirname "$0")" && exec ./ff-server keep . "$@"
