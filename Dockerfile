# syntax=docker/dockerfile:1

FROM python:3.12.8
COPY requirements.txt requirements.txt
ENV PIP_ROOT_USER_ACTION=ignore
RUN pip3 install -r requirements.txt
WORKDIR /iotgraph
CMD [ "python", "./iotgraph.py" ]
#CMD [ "/bin/bash", "-l" ]