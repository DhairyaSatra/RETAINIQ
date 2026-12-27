select
    cast(recency as integer) as months_since_purchase,
    cast(history as double precision) as past_year_spend,
    mens = '1' as bought_mens,
    womens = '1' as bought_womens,
    zip_code as area_type,
    newbie = '1' as is_new_customer,
    channel as purchase_channel,
    segment as arm,
    visit = '1' as visited,
    conversion = '1' as converted,
    cast(spend as double precision) as spend
from {{ source('raw', 'hillstrom') }}
