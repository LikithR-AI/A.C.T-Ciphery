"""Optional compact LSTM definition for engine-level RUL experiments."""


def build_rul_lstm(input_size: int, hidden_size: int = 64):
    try:
        import torch.nn as nn
    except ImportError as exc:  # pragma: no cover - optional dependency
        raise RuntimeError("Install the optional PyTorch stack for LSTM experiments") from exc
    class RULLSTM(nn.Module):
        def __init__(self):
            super().__init__()
            self.encoder = nn.LSTM(input_size=input_size, hidden_size=hidden_size, batch_first=True)
            self.head = nn.Linear(hidden_size, 1)

        def forward(self, values):
            encoded, _ = self.encoder(values)
            return self.head(encoded[:, -1, :])

    return RULLSTM()
