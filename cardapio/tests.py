from django.contrib.auth.models import User
from django.test import TestCase
from .models import Organizacao, Perfil, Categoria, Produto, Mesa, Pedido, ItemPedido


class DashboardMetricasTest(TestCase):
    def setUp(self):
        self.org_a = Organizacao.objects.create(nome='Org A')
        self.org_b = Organizacao.objects.create(nome='Org B')

        self.user_a = User.objects.create_user(username='user_a', password='123')
        self.user_b = User.objects.create_user(username='user_b', password='123')
        Perfil.objects.create(usuario=self.user_a, organizacao=self.org_a)
        Perfil.objects.create(usuario=self.user_b, organizacao=self.org_b)

        cat_a = Categoria.objects.create(nome='Lanches A', organizacao=self.org_a)
        prod_a = Produto.objects.create(nome='Burger A', preco=25.00, categoria=cat_a, organizacao=self.org_a)
        mesa_a = Mesa.objects.create(numero=1, organizacao=self.org_a)

        cat_b = Categoria.objects.create(nome='Lanches B', organizacao=self.org_b)
        prod_b = Produto.objects.create(nome='Burger B', preco=30.00, categoria=cat_b, organizacao=self.org_b)
        mesa_b = Mesa.objects.create(numero=1, organizacao=self.org_b)

        # 2 pedidos na Org A
        for _ in range(2):
            p = Pedido.objects.create(mesa=mesa_a, organizacao=self.org_a)
            ItemPedido.objects.create(pedido=p, produto=prod_a, quantidade=1, preco_unitario=25.00, organizacao=self.org_a)

        # 3 pedidos na Org B
        for _ in range(3):
            p = Pedido.objects.create(mesa=mesa_b, organizacao=self.org_b)
            ItemPedido.objects.create(pedido=p, produto=prod_b, quantidade=2, preco_unitario=30.00, organizacao=self.org_b)

    def test_total_pedidos_isolado_por_organizacao(self):
        self.client.force_login(self.user_a)
        resp = self.client.get('/dashboard/')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.context['kpis']['total_pedidos'], 2)

    def test_receita_e_ranking_apenas_da_organizacao(self):
        self.client.force_login(self.user_a)
        resp = self.client.get('/dashboard/')
        self.assertEqual(resp.context['kpis']['receita_total'], 50.0)
        self.assertEqual(resp.context['ranking'][0]['produto_nome'], 'Burger A')
        self.assertEqual(resp.context['ranking'][0]['total'], 2)

    def test_exportar_csv_apenas_dados_da_organizacao(self):
        self.client.force_login(self.user_a)
        resp = self.client.get('/dashboard/exportar.csv')
        self.assertEqual(resp.status_code, 200)
        conteudo = resp.content.decode('utf-8-sig')
        self.assertIn('Burger A', conteudo)
        self.assertNotIn('Burger B', conteudo)