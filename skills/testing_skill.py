"""Testing and validation skill."""

from skills.skill_types import Skill, SkillMetadata, SkillCategory

TESTING_SKILL = Skill(
    metadata=SkillMetadata(
        name="testing",
        description="Test-driven development, unit testing, and validation best practices",
        category=SkillCategory.CODE,
        version="1.0.0",
        tags=["testing", "pytest", "validation", "tdd"]
    ),
    guidelines="""
When writing tests:

1. **Test Structure**
   - Follow AAA pattern: Arrange, Act, Assert
   - One logical assertion per test
   - Clear, descriptive test names
   - Independent tests (no shared state)

2. **Test Coverage**
   - Test happy path first
   - Test edge cases (empty, null, invalid)
   - Test error conditions
   - Test boundary values

3. **Test Organization**
   - Group related tests in classes
   - Use fixtures for common setup
   - Separate unit, integration, and e2e tests
   - Keep tests fast and focused

4. **Assertions**
   - Use specific assertions: `assertEqual`, not `assertTrue`
   - Include helpful failure messages
   - Test exact values when possible
   - Validate types and structure
""",
    best_practices=[
        "Name tests descriptively: `test_login_with_invalid_credentials_returns_error`",
        "Use pytest fixtures for reusable setup: `@pytest.fixture`",
        "Test one thing per test function",
        "Use parametrize for multiple similar tests: `@pytest.mark.parametrize`",
        "Mock external dependencies: `@patch('module.function')`",
        "Assert exact values, not just truthiness",
        "Test exceptions: `with pytest.raises(ValueError):`",
        "Keep tests simple and readable",
        "Use factories or builders for test data",
        "Run tests frequently during development"
    ],
    common_pitfalls=[
        "Testing implementation details instead of behavior",
        "Tests that depend on execution order",
        "Shared mutable state between tests",
        "Not testing error conditions",
        "Overly complex test setup",
        "Not cleaning up resources (files, connections)",
        "Catching exceptions in tests (use pytest.raises)",
        "Not testing edge cases (empty, null, max values)",
        "Slow tests due to real I/O or network calls",
        "Brittle tests that break on minor changes"
    ],
    examples=[
        """
```python
# Good: Well-structured unit tests
import pytest
from calculator import Calculator

class TestCalculator:
    '''Test suite for Calculator class.'''
    
    @pytest.fixture
    def calc(self):
        '''Provide fresh calculator instance for each test.'''
        return Calculator()
    
    def test_add_positive_numbers(self, calc):
        '''Adding two positive numbers returns correct sum.'''
        result = calc.add(2, 3)
        assert result == 5
    
    def test_add_negative_numbers(self, calc):
        '''Adding negative numbers returns correct sum.'''
        result = calc.add(-2, -3)
        assert result == -5
    
    def test_divide_by_zero_raises_error(self, calc):
        '''Dividing by zero raises ValueError.'''
        with pytest.raises(ValueError, match="Cannot divide by zero"):
            calc.divide(10, 0)
    
    @pytest.mark.parametrize("a,b,expected", [
        (0, 0, 0),
        (1, 0, 1),
        (0, 1, 1),
        (100, 200, 300),
    ])
    def test_add_various_inputs(self, calc, a, b, expected):
        '''Adding various inputs returns expected results.'''
        result = calc.add(a, b)
        assert result == expected
```
""",
        """
```python
# Good: Testing with mocks
from unittest.mock import Mock, patch
import pytest
from api_client import APIClient

class TestAPIClient:
    '''Test API client with mocked requests.'''
    
    @pytest.fixture
    def client(self):
        return APIClient(base_url="https://api.example.com")
    
    @patch('requests.get')
    def test_fetch_user_success(self, mock_get, client):
        '''Fetching user returns parsed data on success.'''
        # Arrange
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {'id': 1, 'name': 'Alice'}
        mock_get.return_value = mock_response
        
        # Act
        result = client.fetch_user(1)
        
        # Assert
        assert result == {'id': 1, 'name': 'Alice'}
        mock_get.assert_called_once_with(
            'https://api.example.com/users/1',
            timeout=30
        )
    
    @patch('requests.get')
    def test_fetch_user_handles_404(self, mock_get, client):
        '''Fetching non-existent user returns None.'''
        mock_response = Mock()
        mock_response.status_code = 404
        mock_get.return_value = mock_response
        
        result = client.fetch_user(999)
        
        assert result is None
```
"""
    ],
    tools_required=["bash", "write_file", "read_file"]
)
