from src.normalizers.craigslist_norm import normalize_craigslist_post
from src.models import Listing
from src.normalizers.craigslist_norm import _hash_url_to_stable_id

def test_normalizer_perfect_data():
    """Test that a perfect raw dictionary returns a perfect Listing object."""
    
    # 1. Arrange: Create fake, perfect data just like the scraper would output
    fake_raw_data = {
        "id": "12345",
        "title": "Beautiful 1BR in Kitsilano",
        "price": "$2,500",
        "url": "https://vancouver.craigslist.org/van/apa/12345.html"
    }
    
    # 2. Act: Pass the fake data into your normalizer
    result = normalize_craigslist_post(fake_raw_data)
    
    # 3. Assert: Prove that your normalizer did its job correctly!
    assert result is not None
    assert result.id == "cl_12345"         # Did it add the cl_ namespace?
    assert result.price == 2500            # Did it strip the $ and comma?
    assert result.neighbourhood == "van"   # Did it extract the neighborhood from the URL?

def test_normalizer_imcomplete_data():
    """Test that a incompletely raw dictionary returns a perfect Listing object."""
    
    # 1. Arrange: Create fake, perfect data just like the scraper would output
    fake_raw_data = {
        "id": "12345",
        # no title
        "price": "$2,500",
        "url": "https://vancouver.craigslist.org/van/apa/12345.html"
    }
    
    # 2. Act: Pass the fake data into your normalizer
    result = normalize_craigslist_post(fake_raw_data)
    
    # 3. Assert: Prove that your normalizer did its job correctly!
    assert result is None



def test_normalizer_no_ID():
    """Test that a incompletely raw dictionary returns a perfect Listing object."""
    
    # 1. Arrange: Create fake data 
    fake_raw_data = {
        # no ID
        "title": "Beautiful 1BR in Kitsilano",
        "price": "$2,500",
        "url": "https://vancouver.craigslist.org/van/apa/12345.html"
    }
    
    # 2. Act: Pass the fake data into your normalizer
    result = normalize_craigslist_post(fake_raw_data)
    
    # 3. Assert: Prove that your normalizer did its job correctly!
    assert result is not None
    expected_ID = _hash_url_to_stable_id(fake_raw_data["url"])
    assert result.id == f"cl_hash_{expected_ID}"     # Did it add the cl_ namespace?
    assert result.price == 2500            # Did it strip the $ and comma?
    assert result.neighbourhood == "van"   # Did it extract the neighborhood from the URL?




def test_normalizer_zero_price():
    """Test that a perfect raw dictionary returns a perfect Listing object."""
    
    # 1. Arrange: Create fake, perfect data just like the scraper would output
    fake_raw_data = {
        "id": "12345",
        "title": "Beautiful 1BR in Kitsilano",
        "price": "",  
        "url": "https://vancouver.craigslist.org/van/apa/12345.html"
    }
    
    # 2. Act: Pass the fake data into your normalizer
    result = normalize_craigslist_post(fake_raw_data)
    
    # 3. Assert: Prove that your normalizer did its job correctly!
    assert result is not None
    assert result.id == "cl_12345"         # Did it add the cl_ namespace?
    assert result.price == 0            # Did it get the price is 0?
    assert result.neighbourhood == "van"   # Did it extract the neighborhood from the URL?