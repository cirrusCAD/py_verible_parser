
#!/usr/bin/env bash

# Exit on error
set -e

# Define Bazelisk version
BAZELISK_VERSION="1.19.0"  # Check latest at https://github.com/bazelbuild/bazelisk/releases
BAZELISK_BIN="bazelisk"

# Download Bazelisk if not present
if [ ! -f "$BAZELISK_BIN" ]; then
    echo "Downloading Bazelisk..."
    curl -LO "https://github.com/bazelbuild/bazelisk/releases/download/v${BAZELISK_VERSION}/bazelisk-linux-amd64"
    mv bazelisk-linux-amd64 $BAZELISK_BIN
    chmod +x $BAZELISK_BIN
fi

# Optional: Ensure .bazelversion exists
if [ ! -f ".bazelversion" ]; then
    echo "8.2.1" > .bazelversion
    echo "Created .bazelversion with Bazel 8.2.1"
fi

# Run Bazel build using Bazelisk
#echo "Building project..."
#./$BAZELISK_BIN build //your:target
