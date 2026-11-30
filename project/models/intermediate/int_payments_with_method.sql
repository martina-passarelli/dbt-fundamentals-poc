with payments as (

      select * from {{ ref('stg_stripe__payments') }}

  ),

  payment_methods as (

      select * from {{ ref('payment_methods') }} --seed

  ),

  final as (

      select
          payments.payment_id,
          payments.order_id,
          payments.payment_method,
          payment_methods.is_card,
          payments.status,
          payments.amount

      from payments

      left join payment_methods using (payment_method)

  )

  select * from final