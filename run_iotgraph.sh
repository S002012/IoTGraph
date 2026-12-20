#!/bin/bash
docker run --name iotgraph --restart=unless-stopped -d -v /var/apps/iotgraph:/iotgraph iotgraph
#docker run --name iotgraph -it  -v /var/apps/iotgraph:/iotgraph iotgraph