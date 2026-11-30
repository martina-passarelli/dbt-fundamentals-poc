with orders as (

      select * from {{ ref('stg_jaffle_shop__orders') }}

  ),

  payments as (

      select * from {{ ref('stg_stripe__payments') }}

  ),

  customer_payments as (

      select
          orders.customer_id,
          sum(payments.amount) as lifetime_value

      from orders

      left join payments
          on orders.order_id = payments.order_id
          and payments.status = 'success'

      group by 1

  )

  select * from customer_payments