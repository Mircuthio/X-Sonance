import torch.nn as nn

from models.base_models import BaseClassifier
from models.layers import Conv2dMaxNorm


class EEGNet(BaseClassifier):

    def __init__(
        self,
        num_classes,
        channels,

        F1=8,
        F2=16,

        kernel1=64,
        kernel2=16,

        pool1=4,
        pool2=8,

        dropout=0.5
    ):

        super(EEGNet, self).__init__()

        self.num_classes = num_classes
        self.channels = channels

        self.layers = nn.Sequential(

            # Temporal Conv

            nn.Conv2d(
                1,
                F1,
                kernel_size=(1, kernel1),
                padding='same',
                bias=False
            ),

            nn.BatchNorm2d(F1),

            # Depthwise Conv

            Conv2dMaxNorm(
                F1,
                F2,
                kernel_size=(channels, 1),
                bias=False,
                groups=F1,
                max_norm_val=1
            ),

            nn.BatchNorm2d(F2),

            nn.ELU(),

            nn.AvgPool2d(
                kernel_size=(1, pool1)
            ),

            nn.Dropout(dropout),

            # Separable Conv

            nn.Conv2d(
                F2,
                F2,
                kernel_size=(1, kernel2),
                bias=False,
                groups=F2
            ),

            nn.Conv2d(
                F2,
                F2,
                kernel_size=(1, 1),
                bias=False
            ),

            nn.BatchNorm2d(F2),

            nn.ELU(),

            nn.AvgPool2d(
                kernel_size=(1, pool2)
            ),

            nn.Dropout(dropout),

            nn.Flatten(),

            nn.LazyLinear(num_classes)

        )

    def forward(self, x):

        return self.layers(x)