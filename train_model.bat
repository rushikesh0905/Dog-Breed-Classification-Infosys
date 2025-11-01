@echo off
echo ========================================
echo Dog Breed Classification - Training
echo ========================================
echo.
echo This will train a high-accuracy ResNet50 model
echo Training will take several hours depending on your hardware
echo.
pause

python train_improved.py --epochs 30 --batch_size 32

echo.
echo ========================================
echo Training Complete!
echo ========================================
echo.
pause

