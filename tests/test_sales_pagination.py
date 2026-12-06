from src.shared.models.client.client_model import Client
from src.shared.models.sale.sale_model import Sale
from src.shared.enums.sale_enums import SaleStatus
from datetime import date


def test_sales_list_returns_all_by_default_and_supports_pages(auth_client, db_session):
    client = Client(name="Cliente", email="pagination@example.com")
    db_session.add(client)
    db_session.commit()
    db_session.add_all([Sale(client_id=client.id) for _ in range(105)])
    db_session.commit()

    all_sales = auth_client.get("/api/sales/list")
    first_page = auth_client.get("/api/sales/list", params={"skip": 0, "limit": 100})
    second_page = auth_client.get("/api/sales/list", params={"skip": 100, "limit": 100})

    assert all_sales.status_code == first_page.status_code == second_page.status_code == 200
    all_ids = [sale["id"] for sale in all_sales.json()]
    first_ids = [sale["id"] for sale in first_page.json()]
    second_ids = [sale["id"] for sale in second_page.json()]
    assert len(all_ids) == 105
    assert len(first_ids) == 100
    assert len(second_ids) == 5
    assert first_ids + second_ids == all_ids


def test_history_filters_orders_and_paginates(auth_client, db_session):
    alice = Client(name="Alicia Gómez", email="alice@example.com")
    bob = Client(name="Roberto", email="bob@example.com")
    db_session.add_all([alice, bob])
    db_session.commit()
    db_session.add_all([
        Sale(client_id=alice.id, sale_date=date(2026, 1, 1), status=SaleStatus.PAID),
        Sale(client_id=alice.id, sale_date=date(2026, 2, 1), status=SaleStatus.CANCELLED),
        Sale(client_id=bob.id, sale_date=date(2026, 2, 1), status=SaleStatus.PAID),
        Sale(client_id=alice.id, sale_date=date(2026, 3, 1), status=SaleStatus.DRAFT),
    ])
    db_session.commit()

    first = auth_client.get('/api/sales/history', params={'limit': 2}).json()
    second = auth_client.get('/api/sales/history', params={'skip': 2, 'limit': 2}).json()
    assert first['total'] == second['total'] == 3
    ids = [item['id'] for item in first['items'] + second['items']]
    assert ids == [3, 2, 1]
    filtered = auth_client.get('/api/sales/history', params={
        'search': 'ALICIA', 'start_date': '2026-02-01', 'end_date': '2026-02-01',
        'sale_status': 'CANCELLED',
    }).json()
    assert filtered['total'] == 1 and filtered['items'][0]['id'] == 2
    assert auth_client.get('/api/sales/history', params={'search': 'v-3'}).json()['total'] == 1
    assert auth_client.get('/api/sales/history', params={'search': '%'}).json()['total'] == 0
    assert auth_client.get('/api/sales/history', params={'sale_status': 'DRAFT'}).status_code == 422

    operational = auth_client.get('/api/sales/page', params={
        'limit': 1, 'skip': 1, 'search': 'ALICIA',
    })
    assert operational.status_code == 200
    assert operational.json()['total'] == 3
    assert [item['id'] for item in operational.json()['items']] == [2]
    drafts = auth_client.get('/api/sales/page', params={
        'sale_status': 'DRAFT', 'recent_since': '2000-01-01T00:00:00Z',
    }).json()
    assert drafts['total'] == 1 and drafts['items'][0]['id'] == 4
