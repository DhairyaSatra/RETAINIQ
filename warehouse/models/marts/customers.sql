select
    *,
    (case when online_security = 'Yes' then 1 else 0 end
     + case when online_backup = 'Yes' then 1 else 0 end
     + case when device_protection = 'Yes' then 1 else 0 end
     + case when tech_support = 'Yes' then 1 else 0 end
     + case when streaming_tv = 'Yes' then 1 else 0 end
     + case when streaming_movies = 'Yes' then 1 else 0 end) as addon_count
from {{ ref('stg_telco') }}
