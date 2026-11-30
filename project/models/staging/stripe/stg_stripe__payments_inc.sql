{{ config(materialized='incremental', unique_key='payment_id') }} --elabora solo le righe nuove
select
    id as payment_id,
    orderid as order_id,
    paymentmethod as payment_method,
    status,
    {{ cents_to_dollars('amount') }} as amount,
    created as created_at
from {{ source('stripe', 'payment') }}
{% if is_incremental() %}
    where created > (select max(created_at) from {{ this }})
{% endif %}