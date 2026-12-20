# Kết quả thực nghiệm Knapsack 0/1

Giới hạn mỗi thuật toán là 10 giây. Nguồn từng ca nằm trong cột Nguồn. Dữ liệu sinh dùng W bằng một nửa tổng trọng lượng, với v = w + r và r trong [1,20] cho nhóm tương quan mạnh. Các tệp benchmark giữ nguyên sức chứa của nguồn.

| Dữ liệu | n | Nguồn | BT (ms) | Trạng thái BT | ACO (ms) | Trạng thái ACO | Giá trị BT | Giá trị ACO | Gap (%) |
|---|---:|---|---:|---|---:|---|---:|---:|---:|
| uncorrelated | 30 | Zenodo:KB002001 | 0.531 | optimal | 91.166 | completed | 13903 | 13903 | 0.0000 |
| uncorrelated | 50 | kplib:R01000/s000 | 0.558 | optimal | 132.432 | completed | 20995 | 20995 | 0.0000 |
| uncorrelated | 100 | kplib:R01000/s000 | 2.534 | optimal | 223.706 | completed | 46537 | 46537 | 0.0000 |
| uncorrelated | 200 | kplib:R01000/s000 | 2.829 | optimal | 396.761 | completed | 84317 | 84311 | 0.0071 |
| uncorrelated | 500 | kplib:R01000/s000 | 2.126 | optimal | 920.428 | completed | 207992 | 207897 | 0.0457 |
| strongly_correlated | 30 | Zenodo:KB002201 | 0.754 | optimal | 52.502 | completed | 7847 | 7847 | 0.0000 |
| strongly_correlated | 50 | kplib:R01000/s000 | 21.582 | optimal | 81.618 | completed | 17539 | 17539 | 0.0000 |
| strongly_correlated | 100 | kplib:R01000/s000 | 110.556 | optimal | 162.110 | completed | 35617 | 35603 | 0.0393 |
| strongly_correlated | 200 | kplib:R01000/s000 | 10000.093 | timeout | 346.611 | completed | 65363 | 65162 | Chưa xác nhận |
| strongly_correlated | 500 | kplib:R01000/s000 | 10000.184 | timeout | 930.117 | completed | 162178 | 160642 | Chưa xác nhận |

## Nhận xét về ngưỡng thời gian

- uncorrelated: BT hết hạn lần đầu ở n = chưa quan sát. Khi cả hai hoàn tất, ACO nhanh hơn ở chưa quan sát. ACO hoàn tất trong khi BT hết hạn ở chưa quan sát.
- strongly_correlated: BT hết hạn lần đầu ở n = 200. Khi cả hai hoàn tất, ACO nhanh hơn ở chưa quan sát. ACO hoàn tất trong khi BT hết hạn ở [200, 500].

Các ngưỡng trên chỉ mô tả những mẫu đã chạy. Khi BT hết hạn, giá trị BT là nghiệm khả thi tốt nhất đã tìm thấy và gap tối ưu chưa xác nhận. Khi ACO hết hạn, giá trị là nghiệm tốt nhất tại thời điểm dừng. Cần thêm mẫu quanh ngưỡng để xác định điểm hòa vốn ổn định.
