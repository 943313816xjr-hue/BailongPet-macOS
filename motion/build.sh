set -eu
clang++ -dynamiclib -fobjc-arc -std=c++17 -mmacosx-version-min=14.0 -O3 -framework Metal -framework QuartzCore -framework AppKit motion/Display.mm motion/Clean.cpp motion/Idle.cpp -o motion/PetMotion.dylib
