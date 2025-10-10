FROM ubuntu@sha256:59a458b76b4e8896031cd559576eac7d6cb53a69b38ba819fb26518536368d86

# Installing required packages
RUN apt-get update \
	&& apt-get install -y maven openjdk-21-jdk-headless \
	&& apt-get install -y python3-pip python3-bitarray python3-networkx python3-pydot python3-cftime python3-cloudpickle python3-dask python3-dateutil python3-scipy python3-toolz python3-xarray python3-portalocker python3-pluggy python3-pandas python3-packaging python3-numpy python3-locket python3-iniconfig python3-fsspec \
	&& apt-get remove -y python3-zipp \
	&& pip install --break-system-packages dfa python-sat[aiger,approxmc,cryptosat,pblib] \
	&& rm -rf /var/lib/apt/lists/* /var/cache/apt/archives/* /var/cache/apt/*.bin 

ARG USERID=1000

RUN deluser ubuntu \
	&& adduser --uid $USERID learning

WORKDIR /home/learning

USER learning

COPY --chown=learning data data/
COPY --chown=learning roll roll/
COPY --chown=learning dfaminer dfaminer/
COPY --chown=learning decomposed_dfa decomposed_dfa/
COPY --chown=learning learning.py .

# Compiling ROLL
RUN cd /home/learning/roll \
	&& ./build.sh \
	&& rm -r /home/learning/.m2

CMD [ "bash" ]