#!/bin/bash

module load gcc/10.2

export CC=$(which gcc)
export CXX=$(which g++)
export BAZEL_USE_CPP_ONLY_TOOLCHAIN=1

if [ ! -f "bazelisk" ]; then
	bazelisk_download.sh
fi

stdPath=/tools/cadence/ic/23.10.140/tools.lnx86/TPtools/libstdc++6/lib64

add_to_env_var_if_missing() {
    local var_name="$1"
    local new_value="$2"
    
    # Get current value using indirect expansion
    local current_value="${!var_name}"

    # Check if value already present
    if [[ ":$current_value:" == *":$new_value:"* ]]; then
        echo "$new_value already exists in \$$var_name"
    else
        export "$var_name"="$new_value${current_value:+:$current_value}"
        echo "Added $new_value to \$$var_name"
    fi
}

#add_to_env_var_if_missing LD_LIBRARY_PATH $stdPath

