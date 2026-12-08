# Arsitektur Multi-Task Learning (MTL) Hard Parameter Sharing untuk radiograf OPG.

import torch
import torch.nn as nn
import torchvision.models as tv_models
import timm

NUM_CLASSES_BINARY = 1
NUM_CLASSES_MULTI = 6
HIDDEN_DIM = 256
DROPOUT_RATE = 0.3


# Buat satu kepala klasifikasi task-specific (Dropout -> Linear -> LayerNorm -> GELU -> Linear)
def _make_head(in_features, out_features, dropout_rate=DROPOUT_RATE):
    return nn.Sequential(
        nn.Dropout(dropout_rate),
        nn.Linear(in_features, HIDDEN_DIM),
        nn.LayerNorm(HIDDEN_DIM),
        nn.GELU(),
        nn.Dropout(dropout_rate),
        nn.Linear(HIDDEN_DIM, out_features),
    )


# Modul Spatial Attention CBAM untuk memusatkan fitur pada area lesi patologis
class SpatialAttention(nn.Module):
    # Inisialisasi konvolusi 2D dan aktivasi sigmoid untuk peta atensi spasial
    def __init__(self, kernel_size=7):
        super().__init__()
        self.conv = nn.Conv2d(2, 1, kernel_size=kernel_size, padding=kernel_size // 2, bias=False)
        self.sigmoid = nn.Sigmoid()

    # Hitung bobot atensi spasial dari gabungan avg-pooling dan max-pooling channel
    def forward(self, x):
        avg_out = torch.mean(x, dim=1, keepdim=True)
        max_out, _ = torch.max(x, dim=1, keepdim=True)
        attn = self.sigmoid(self.conv(torch.cat([avg_out, max_out], dim=1)))
        return x * attn


# Arsitektur MTL utama berbasis ConvNeXt V2 dengan modul Spatial Attention
class MultiTaskConvNeXtV2(nn.Module):
    # Inisialisasi backbone ConvNeXt V2, spatial attention, dan dual head
    def __init__(self, model_name='convnextv2_tiny', pretrained=True, dropout_rate=DROPOUT_RATE):
        super().__init__()
        self.backbone = timm.create_model(model_name, pretrained=pretrained, num_classes=0)
        nf = self.backbone.num_features

        self.spatial_attention = SpatialAttention(kernel_size=7)
        self.global_pool = nn.AdaptiveAvgPool2d((1, 1))
        self.head_binary = _make_head(nf, NUM_CLASSES_BINARY, dropout_rate=dropout_rate)
        self.head_multiclass = _make_head(nf, NUM_CLASSES_MULTI, dropout_rate=dropout_rate)

    # Forward pass menghasilkan logit Task 1 (biner) dan Task 2 (6 kelas)
    def forward(self, x):
        feat = self.backbone.forward_features(x)
        feat = self.spatial_attention(feat)
        feat = self.global_pool(feat).flatten(1)

        out_bin = self.head_binary(feat).squeeze(1)
        out_multi = self.head_multiclass(feat)
        return out_bin, out_multi


# Arsitektur MTL pembanding berbasis ResNet-50
class MultiTaskResNet50(nn.Module):
    # Inisialisasi backbone ResNet-50 dan dual classification head
    def __init__(self, pretrained=True, dropout_rate=DROPOUT_RATE):
        super().__init__()
        weights = tv_models.ResNet50_Weights.DEFAULT if pretrained else None
        self.backbone = tv_models.resnet50(weights=weights)

        nf = self.backbone.fc.in_features
        self.backbone.fc = nn.Identity()

        self.head_binary = _make_head(nf, NUM_CLASSES_BINARY, dropout_rate=dropout_rate)
        self.head_multiclass = _make_head(nf, NUM_CLASSES_MULTI, dropout_rate=dropout_rate)

    # Forward pass menghasilkan logit Task 1 (biner) dan Task 2 (6 kelas)
    def forward(self, x):
        feat = self.backbone(x)
        out_bin = self.head_binary(feat).squeeze(1)
        out_multi = self.head_multiclass(feat)
        return out_bin, out_multi


# Arsitektur MTL pembanding berbasis VGG-16 Batch Normalization
class MultiTaskVGG16(nn.Module):
    # Inisialisasi backbone VGG-16 BN dan dual classification head
    def __init__(self, pretrained=True, dropout_rate=DROPOUT_RATE):
        super().__init__()
        weights = tv_models.VGG16_BN_Weights.DEFAULT if pretrained else None
        self.features = tv_models.vgg16_bn(weights=weights).features

        self.avgpool = nn.AdaptiveAvgPool2d((1, 1))
        nf = 512

        self.head_binary = _make_head(nf, NUM_CLASSES_BINARY, dropout_rate=dropout_rate)
        self.head_multiclass = _make_head(nf, NUM_CLASSES_MULTI, dropout_rate=dropout_rate)

    # Forward pass menghasilkan logit Task 1 (biner) dan Task 2 (6 kelas)
    def forward(self, x):
        feat = self.avgpool(self.features(x)).flatten(1)
        out_bin = self.head_binary(feat).squeeze(1)
        out_multi = self.head_multiclass(feat)
        return out_bin, out_multi


# Peta registrasi factory untuk instansiasi dinamis model MTL
MODEL_REGISTRY = {
    'atto': lambda pt, dr=DROPOUT_RATE: MultiTaskConvNeXtV2('convnextv2_atto', pt, dropout_rate=dr),
    'femto': lambda pt, dr=DROPOUT_RATE: MultiTaskConvNeXtV2('convnextv2_femto', pt, dropout_rate=dr),
    'convnext': lambda pt, dr=DROPOUT_RATE: MultiTaskConvNeXtV2('convnextv2_tiny', pt, dropout_rate=dr),
    'tiny': lambda pt, dr=DROPOUT_RATE: MultiTaskConvNeXtV2('convnextv2_tiny', pt, dropout_rate=dr),
    'resnet': lambda pt, dr=DROPOUT_RATE: MultiTaskResNet50(pt, dropout_rate=dr),
    'resnet50': lambda pt, dr=DROPOUT_RATE: MultiTaskResNet50(pt, dropout_rate=dr),
    'vgg': lambda pt, dr=DROPOUT_RATE: MultiTaskVGG16(pt, dropout_rate=dr),
    'vgg16': lambda pt, dr=DROPOUT_RATE: MultiTaskVGG16(pt, dropout_rate=dr),
}


# Factory untuk membuat instance model MTL berdasarkan nama arsitektur
def get_mtl_model(model_type='convnext', pretrained=True, dropout_rate=DROPOUT_RATE):
    key = model_type.lower()

    for name, builder in MODEL_REGISTRY.items():
        if name in key:
            return builder(pretrained, dropout_rate)

    valid = 'convnext_tiny, convnext_atto, convnext_femto, resnet50, vgg16'
    raise ValueError(f"Model '{model_type}' tidak dikenali. Pilihan: {valid}")


# =============================================================================
# Self-Test
# =============================================================================

# Pengujian unit mandiri untuk memverifikasi bentuk tensor luaran kedua task dan total jumlah parameter untuk setiap arsitektur.
if __name__ == "__main__":
    x = torch.randn(2, 3, 224, 448)
    print("\nCek output shape semua model:\n")
    for name in ['convnext_tiny', 'convnext_atto', 'convnext_femto', 'resnet50', 'vgg16']:
        m = get_mtl_model(name, pretrained=False)
        ob, om = m(x)
        n = sum(p.numel() for p in m.parameters())
        print(f"  {name:16s} | Params: {n / 1e6:.2f}M | Task1: {ob.shape} | Task2: {om.shape}")
