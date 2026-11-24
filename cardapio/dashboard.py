from django.db.models import Count, Sum, Q, F
from django.db.models.functions import TruncMonth
from .models import Pedido, ItemPedido


def calcular_metricas(pedidos_qs, itens_qs):
    # 1. KPIs gerais (1 consulta com aggregate)
    kpis_pedidos = pedidos_qs.aggregate(
        total_pedidos=Count('id'),
        mesas_atendidas=Count('mesa', distinct=True),
        abertos=Count('id', filter=Q(status__iexact='aberto')) if hasattr(Pedido, 'status') else Count('id'),
    )
    kpis_itens = itens_qs.aggregate(
        itens_vendidos=Sum('quantidade'),
        receita_total=Sum(F('quantidade') * F('preco_unitario')),
    )

    kpis = {
        'total_pedidos': kpis_pedidos['total_pedidos'] or 0,
        'mesas_atendidas': kpis_pedidos['mesas_atendidas'] or 0,
        'itens_vendidos': kpis_itens['itens_vendidos'] or 0,
        'receita_total': float(kpis_itens['receita_total'] or 0),
    }

    # 2. Ranking: Top 5 produtos mais vendidos
    ranking_qs = (
        itens_qs.values('produto__nome')
        .annotate(total_qtd=Sum('quantidade'))
        .order_by('-total_qtd')[:5]
    )
    ranking = [
        {'produto_nome': r['produto__nome'], 'total': r['total_qtd'] or 0}
        for r in ranking_qs
    ]

    # 3. Série temporal: Pedidos por mês (sempre order_by no fim)
    por_mes_qs = (
        pedidos_qs.annotate(mes=TruncMonth('data_criacao'))
        .values('mes')
        .annotate(total=Count('id'))
        .order_by('mes')
    )
    por_mes = [
        {
            'mes': r['mes'].strftime('%m/%Y') if r['mes'] else 'Sem data',
            'total': r['total'],
        }
        for r in por_mes_qs
    ]

    # 4. Distribuição: Pedidos por status (para gráfico de barras, evitando pizza)
    if hasattr(Pedido, 'status'):
        dist_qs = (
            pedidos_qs.values('status')
            .annotate(total=Count('id'))
            .order_by('-total')
        )
        distribuicao = [
            {'rotulo': d['status'] or 'Sem status', 'total': d['total']}
            for d in dist_qs
        ]
    else:
        dist_qs = (
            itens_qs.values('produto__categoria__nome')
            .annotate(total=Sum('quantidade'))
            .order_by('-total')
        )
        distribuicao = [
            {'rotulo': d['produto__categoria__nome'] or 'Sem categoria', 'total': d['total'] or 0}
            for d in dist_qs
        ]

    return {
        'kpis': kpis,
        'ranking': ranking,
        'por_mes': por_mes,
        'distribuicao': distribuicao,
    }