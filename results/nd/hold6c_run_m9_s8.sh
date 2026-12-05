#!/bin/zsh
# Holds #6c (its wait pattern matches "run_m9_s8.sh") while the Genie runner is fixed; exits when the file below exists.
until [ -e /private/tmp/claude-501/-Users-shubhamgupta-Desktop-field-mind/97cb8bf9-7f09-49c1-b117-2c36e173b976/scratchpad/genie_ready ]; do sleep 10; done
