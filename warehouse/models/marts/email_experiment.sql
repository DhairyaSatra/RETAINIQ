-- A different population from `customers`: never join the two.
select
    *,
    arm <> 'No E-Mail' as emailed
from {{ ref('stg_hillstrom') }}
