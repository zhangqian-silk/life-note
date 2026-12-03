# Steam 市场与挂刀工具

记录 Steam 社区市场常用的挂刀行情入口与批量出售 URL 构造方式。

## 1. 挂刀行情站

- [Steam 挂刀行情站（iFlow）](https://www.iflow.work/?page_num=1&platforms=buff-igxe-uuyp-eco&games=csgo-dota2&sort_by=sell&min_price=1&max_price=5000&min_volume=1000&max_latency=0)

> 说明：链接中的 `games=csgo-dota2` 为行情站保留的历史筛选参数，覆盖 **CS2（原 CS:GO）** 与 **Dota 2** 饰品在 BUFF、IGXE、悠悠有品、ECO 等平台的挂刀比例。

## 2. 社区市场批量出售（Multisell）

Steam 社区市场支持将单件商品页链接转换为批量出售页面，适合一次性挂单出售多个同名武器箱或消耗品。

### 2.1 URL 转换规则

- **单件商品页**：

  ```text
  https://steamcommunity.com/market/listings/{AppID}/{商品英文名}
  ```

- **对应批量出售页**：

  ```text
  https://steamcommunity.com/market/multisell?appid={AppID}&contextid=2&items[]={商品英文名}
  ```

### 2.2 常见游戏 AppID 速查

|游戏|AppID|说明|
|:---|:---|:---|
|**CS2（原 CS:GO）**|`730`|武器箱、贴纸、饰品均使用 `contextid=2`。|
|**Dota 2**|`570`|游戏内珍藏、饰品使用 `contextid=2`。|
|**Team Fortress 2**|`440`|钥匙、箱子等使用 `contextid=2`。|

### 2.3 转换示例（CS2 武器箱）

- **千瓦武器箱（Kilowatt Case）**
  - 商品页：`https://steamcommunity.com/market/listings/730/Kilowatt%20Case`
  - 批量出售：`https://steamcommunity.com/market/multisell?appid=730&contextid=2&items[]=Kilowatt%20Case`
- **光谱 2 号武器箱（Spectrum 2 Case）**
  - 商品页：`https://steamcommunity.com/market/listings/730/Spectrum%202%20Case`
  - 批量出售：`https://steamcommunity.com/market/multisell?appid=730&contextid=2&items[]=Spectrum%202%20Case`

### 2.4 使用提示

- **保留 URL 编码**：商品英文名中的空格需保留为 `%20`（直接从商品页 URL 最后一段复制即可）。
- **同时批量卖多种物品**：可在链接末尾继续追加 `&items[]={第二个商品英文名}`。
- **手续费与确认**：Steam 社区市场会扣除约 15% 手续费（Steam 5% + 游戏方 10%），批量上架前注意核对单价并完成 Steam 手机令牌确认。
