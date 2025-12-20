# Enable core dumps
ulimit -c unlimited

mkdir -p build/cores

# Ensure we start fresh
rm -f core* build/cores/*

# List of demos
DEMOS=("demo_stackoverflow" "demo_doublefree" "demo_useafterfree" "demo_bufferoverflow" "demo_divzero" "demo_abort")

for demo in "${DEMOS[@]}"; do
    echo "Running build/bin/$demo..."
    
    # Run binary, ignore crash output
    ./build/bin/$demo > /dev/null 2>&1
    
    # Check for core file
    # Note: In this environment, core dumps seem to be named 'core' in the current directory
    if [ -f core ]; then
        echo "  -> Core dump generated. Moving to build/cores/core_$demo"
        mv core "build/cores/core_$demo"
    else
        echo "  -> NO core dump found for $demo"
    fi
    echo "--------------------------------"
done

echo "Scenario generation complete."
ls -l build/cores/
