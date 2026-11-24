import csv
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import HttpResponse
from .models import Produto, Categoria, Mesa, Pedido, ItemPedido
from .dashboard import calcular_metricas
from .forms import filtrar_periodo_pedidos


def org_atual(request):
    return request.user.perfil.organizacao


def _sanitizar_csv(valor):
    texto = str(valor) if valor is not None else ''
    if texto.startswith(('=', '+', '-', '@')):
        return "'" + texto
    return texto


@login_required
def home(request):
    org = org_atual(request)
    produtos = Produto.objects.filter(organizacao=org).select_related('categoria')

    # Busca e Filtros
    q = request.GET.get('q', '')
    categoria_id = request.GET.get('categoria', '')

    filtros = Q()
    if q:
        filtros &= Q(nome__icontains=q)
    if categoria_id:
        filtros &= Q(categoria_id=categoria_id)

    produtos = produtos.filter(filtros)
    categorias = Categoria.objects.filter(organizacao=org)

    return render(request, 'cardapio/home.html', {
        'pratos': produtos,
        'categorias': categorias,
        'q': q,
        'categoria_id': categoria_id,
    })


@login_required
def criar_prato(request):
    org = org_atual(request)
    erro = None
    categorias = Categoria.objects.filter(organizacao=org)

    if request.method == 'POST':
        nome = request.POST.get('nome')
        descricao = request.POST.get('descricao')
        preco = request.POST.get('preco')
        categoria_id = request.POST.get('categoria')

        try:
            preco_float = float(preco)
            if preco_float <= 0:
                erro = "O preço do produto deve ser maior que zero."
        except (ValueError, TypeError):
            erro = "Insira um valor numérico válido para o preço."

        if not erro:
            categoria = get_object_or_404(Categoria, id=categoria_id, organizacao=org)
            Produto.objects.create(
                organizacao=org,
                nome=nome,
                descricao=descricao,
                preco=preco_float,
                categoria=categoria
            )
            return redirect('home')

    return render(request, 'cardapio/form_pedido.html', {
        'categorias': categorias,
        'erro': erro
    })


@login_required
def criar_pedido(request):
    org = org_atual(request)
    produtos = Produto.objects.filter(organizacao=org, disponivel=True)
    mesas = Mesa.objects.filter(organizacao=org)
    erro = None

    if request.method == 'POST':
        mesa_id = request.POST.get('mesa')
        produto_id = request.POST.get('produto')
        quantidade = request.POST.get('quantidade', 1)

        if not mesa_id or not produto_id:
            erro = "Por favor, selecione a mesa e o produto."
        else:
            try:
                qtd_int = int(quantidade)
                if qtd_int <= 0:
                    erro = "A quantidade deve ser pelo menos 1."
            except (ValueError, TypeError):
                erro = "Quantidade inválida."

        if not erro:
            mesa = get_object_or_404(Mesa, id=mesa_id, organizacao=org)
            produto = get_object_or_404(Produto, id=produto_id, organizacao=org)

            pedido = Pedido.objects.create(
                organizacao=org,
                mesa=mesa
            )
            ItemPedido.objects.create(
                organizacao=org,
                pedido=pedido,
                produto=produto,
                quantidade=qtd_int,
                preco_unitario=produto.preco
            )
            return redirect('home')

    return render(request, 'cardapio/form_pedido.html', {
        'produtos': produtos,
        'mesas': mesas,
        'erro': erro
    })


@login_required
def dashboard(request):
    org = org_atual(request)

    pedidos_base = Pedido.objects.filter(organizacao=org).select_related('mesa')
    pedidos_filtrado, form = filtrar_periodo_pedidos(request, pedidos_base)

    itens_filtrado = (
        ItemPedido.objects.filter(organizacao=org, pedido__in=pedidos_filtrado)
        .select_related('pedido', 'produto', 'produto__categoria')
    )

    metricas = calcular_metricas(pedidos_filtrado, itens_filtrado)

    contexto = {
        'org': org,
        'form': form,
        'kpis': metricas['kpis'],
        'ranking': metricas['ranking'],
        'por_mes': metricas['por_mes'],
        'distribuicao': metricas['distribuicao'],
    }
    return render(request, 'cardapio/dashboard.html', contexto)


@login_required
def exportar_csv(request):
    org = org_atual(request)

    pedidos_base = Pedido.objects.filter(organizacao=org).select_related('mesa')
    pedidos_filtrado, _ = filtrar_periodo_pedidos(request, pedidos_base)

    itens = (
        ItemPedido.objects.filter(organizacao=org, pedido__in=pedidos_filtrado)
        .select_related('pedido', 'pedido__mesa', 'produto')
        .order_by('-id')
    )

    resp = HttpResponse(content_type='text/csv; charset=utf-8')
    resp['Content-Disposition'] = 'attachment; filename="relatorio_cardapio.csv"'
    resp.write('\ufeff')

    writer = csv.writer(resp)
    writer.writerow(['Pedido ID', 'Mesa', 'Produto', 'Quantidade', 'Preço Unitário', 'Subtotal'])

    for item in itens:
        subtotal = (item.quantidade or 0) * (item.preco_unitario or 0)
        writer.writerow([
            _sanitizar_csv(item.pedido_id),
            _sanitizar_csv(getattr(item.pedido.mesa, 'numero', '')),
            _sanitizar_csv(item.produto.nome),
            _sanitizar_csv(item.quantidade),
            _sanitizar_csv(item.preco_unitario),
            _sanitizar_csv(subtotal),
        ])

    return resp