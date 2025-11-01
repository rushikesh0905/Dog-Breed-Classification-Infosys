import torch
import torch.nn as nn
import torchvision.models as models

def create_model(num_classes=120):
    model = models.efficientnet_b4(pretrained=True)
    
    # Freeze early layers
    for param in model.features[:6].parameters():
        param.requires_grad = False
    
    # Replace classifier
    model.classifier = nn.Sequential(
        nn.Dropout(p=0.4),
        nn.Linear(in_features=1792, out_features=num_classes)
    )
    
    return model
