"""大作业 20 题测试集：15 个 Python（可执行测试）+ 5 个 C++（编译检查）。

每个任务包含：题目描述、带 bug 的代码、测试代码。
- Python 任务：测试代码追加到修复代码后运行，最后打印 ALL_TESTS_PASSED 表示通过。
- C++ 任务：check_mode="compile"，只检查修复后的代码能否通过 g++ -c 编译
  （Windows 智能应用控制会阻止运行未签名 exe）。
"""

TASKS = [
    # ---------------- Python 1-15 ----------------
    {
        "id": "py_add",
        "language": "python",
        "title": "Python 1：加法函数",
        "description": "add(a, b) 应该返回 a + b。当前 add(2, 3) 输出 -1，期望输出 5。",
        "buggy_code": (
            "def add(a, b):\n"
            "    return a - b\n"
            "\n"
            "print(add(2, 3))\n"
        ),
        "test_code": (
            "assert add(2, 3) == 5\n"
            "assert add(-1, 1) == 0\n"
            "assert add(0, 0) == 0\n"
            "print('ALL_TESTS_PASSED')\n"
        ),
    },
    {
        "id": "py_find_max",
        "language": "python",
        "title": "Python 2：找最大值",
        "description": (
            "find_max(nums) 应该返回列表中的最大值。"
            "当前对全是负数的列表 [-5, -2, -9] 返回 0，期望返回 -2。"
        ),
        "buggy_code": (
            "def find_max(nums):\n"
            "    max_val = 0\n"
            "    for x in nums:\n"
            "        if x > max_val:\n"
            "            max_val = x\n"
            "    return max_val\n"
            "\n"
            "print(find_max([-5, -2, -9]))\n"
        ),
        "test_code": (
            "assert find_max([-5, -2, -9]) == -2\n"
            "assert find_max([3, 1, 2]) == 3\n"
            "assert find_max([7]) == 7\n"
            "print('ALL_TESTS_PASSED')\n"
        ),
    },
    {
        "id": "py_is_prime",
        "language": "python",
        "title": "Python 3：判断质数",
        "description": (
            "is_prime(n) 应该判断 n 是否为质数。"
            "当前 is_prime(1) 返回 True，期望返回 False；is_prime(2) 应返回 True，is_prime(9) 应返回 False。"
        ),
        "buggy_code": (
            "def is_prime(n):\n"
            "    if n < 2:\n"
            "        return True\n"
            "    for i in range(2, n):\n"
            "        if n % i == 0:\n"
            "            return False\n"
            "    return True\n"
            "\n"
            "print(is_prime(1), is_prime(2), is_prime(9))\n"
        ),
        "test_code": (
            "assert is_prime(1) is False\n"
            "assert is_prime(2) is True\n"
            "assert is_prime(9) is False\n"
            "assert is_prime(13) is True\n"
            "print('ALL_TESTS_PASSED')\n"
        ),
    },
    {
        "id": "py_average",
        "language": "python",
        "title": "Python 4：计算平均值",
        "description": (
            "average(nums) 应该返回列表的平均值。"
            "当前 average([1, 2, 3]) 输出 1.0，期望输出 2.0。"
        ),
        "buggy_code": (
            "def average(nums):\n"
            "    return sum(nums) / len(nums) - 1\n"
            "\n"
            "print(average([1, 2, 3]))\n"
        ),
        "test_code": (
            "assert average([1, 2, 3]) == 2.0\n"
            "assert average([10, 20]) == 15.0\n"
            "assert average([5]) == 5.0\n"
            "print('ALL_TESTS_PASSED')\n"
        ),
    },
    {
        "id": "py_factorial",
        "language": "python",
        "title": "Python 5：阶乘",
        "description": (
            "factorial(n) 应该返回 n!。当前 factorial(5) 返回 24，期望返回 120；"
            "并且 factorial(0) 和 factorial(1) 都应返回 1。"
        ),
        "buggy_code": (
            "def factorial(n):\n"
            "    result = 1\n"
            "    for i in range(1, n):\n"
            "        result *= i\n"
            "    return result\n"
            "\n"
            "print(factorial(5))\n"
        ),
        "test_code": (
            "assert factorial(5) == 120\n"
            "assert factorial(3) == 6\n"
            "assert factorial(1) == 1\n"
            "assert factorial(0) == 1\n"
            "print('ALL_TESTS_PASSED')\n"
        ),
    },
    {
        "id": "py_count_vowels",
        "language": "python",
        "title": "Python 6：统计元音字母",
        "description": (
            "count_vowels(s) 应该统计字符串中元音字母（a/e/i/o/u）的个数，不区分大小写。"
            "当前 count_vowels('Hello WORLD') 返回 2，期望返回 3。"
        ),
        "buggy_code": (
            "def count_vowels(s):\n"
            "    return sum(1 for ch in s if ch in 'aeiou')\n"
            "\n"
            "print(count_vowels('Hello WORLD'))\n"
        ),
        "test_code": (
            "assert count_vowels('Hello WORLD') == 3\n"
            "assert count_vowels('AEIOU') == 5\n"
            "assert count_vowels('xyz') == 0\n"
            "print('ALL_TESTS_PASSED')\n"
        ),
    },
    {
        "id": "py_reverse_words",
        "language": "python",
        "title": "Python 7：反转单词顺序",
        "description": (
            "reverse_words(s) 应该按单词反转顺序，并去掉多余空格。"
            "当前 reverse_words('hello world') 返回 'hello world'，期望返回 'world hello'。"
        ),
        "buggy_code": (
            "def reverse_words(s):\n"
            "    return ' '.join(s.split())\n"
            "\n"
            "print(reverse_words('hello world'))\n"
        ),
        "test_code": (
            "assert reverse_words('hello world') == 'world hello'\n"
            "assert reverse_words('a b c') == 'c b a'\n"
            "assert reverse_words('  hello   world  ') == 'world hello'\n"
            "assert reverse_words('') == ''\n"
            "print('ALL_TESTS_PASSED')\n"
        ),
    },
    {
        "id": "py_binary_search",
        "language": "python",
        "title": "Python 8：二分查找",
        "description": (
            "binary_search(arr, target) 在升序列表 arr 中查找 target，返回下标或 -1。"
            "当前查找不存在的大元素（如 8）时会下标越界，期望返回 -1。"
        ),
        "buggy_code": (
            "def binary_search(arr, target):\n"
            "    lo, hi = 0, len(arr)\n"
            "    while lo <= hi:\n"
            "        mid = (lo + hi) // 2\n"
            "        if arr[mid] == target:\n"
            "            return mid\n"
            "        elif arr[mid] < target:\n"
            "            lo = mid + 1\n"
            "        else:\n"
            "            hi = mid - 1\n"
            "    return -1\n"
            "\n"
            "print(binary_search([1, 3, 5, 7], 8))\n"
        ),
        "test_code": (
            "assert binary_search([1, 3, 5, 7], 5) == 2\n"
            "assert binary_search([1, 3, 5, 7], 1) == 0\n"
            "assert binary_search([1, 3, 5, 7], 7) == 3\n"
            "assert binary_search([1, 3, 5, 7], 8) == -1\n"
            "assert binary_search([], 1) == -1\n"
            "print('ALL_TESTS_PASSED')\n"
        ),
    },
    {
        "id": "py_second_largest",
        "language": "python",
        "title": "Python 9：第二大的数",
        "description": (
            "second_largest(nums) 应该返回去重后第二大的数；不足两个不同元素时返回 None。"
            "当前 second_largest([3, 1, 4, 2]) 返回 4，期望返回 3。"
        ),
        "buggy_code": (
            "def second_largest(nums):\n"
            "    unique = sorted(set(nums))\n"
            "    if len(unique) < 2:\n"
            "        return None\n"
            "    return unique[-1]\n"
            "\n"
            "print(second_largest([3, 1, 4, 2]))\n"
        ),
        "test_code": (
            "assert second_largest([3, 1, 4, 2]) == 3\n"
            "assert second_largest([5, 5, 4]) == 4\n"
            "assert second_largest([7]) is None\n"
            "assert second_largest([1, 2]) == 1\n"
            "print('ALL_TESTS_PASSED')\n"
        ),
    },
    {
        "id": "py_unique",
        "language": "python",
        "title": "Python 10：保序去重",
        "description": (
            "unique(nums) 应该去重并保持元素第一次出现的顺序。"
            "当前 unique([3, 1, 3, 2, 1]) 返回顺序不可靠（可能是 [1, 2, 3]），期望返回 [3, 1, 2]。"
        ),
        "buggy_code": (
            "def unique(nums):\n"
            "    return list(set(nums))\n"
            "\n"
            "print(unique([3, 1, 3, 2, 1]))\n"
        ),
        "test_code": (
            "assert unique([3, 1, 3, 2, 1]) == [3, 1, 2]\n"
            "assert unique([1, 1, 1]) == [1]\n"
            "assert unique([]) == []\n"
            "print('ALL_TESTS_PASSED')\n"
        ),
    },
    {
        "id": "py_balanced",
        "language": "python",
        "title": "Python 11：括号匹配",
        "description": (
            "is_balanced(s) 应该判断只含圆括号的字符串是否合法匹配。"
            "当前 is_balanced(')(') 返回 True，期望返回 False。"
        ),
        "buggy_code": (
            "def is_balanced(s):\n"
            "    return s.count('(') == s.count(')')\n"
            "\n"
            "print(is_balanced(')('))\n"
        ),
        "test_code": (
            "assert is_balanced('()') is True\n"
            "assert is_balanced('(())') is True\n"
            "assert is_balanced(')(') is False\n"
            "assert is_balanced('(()') is False\n"
            "assert is_balanced('') is True\n"
            "print('ALL_TESTS_PASSED')\n"
        ),
    },
    {
        "id": "py_fib",
        "language": "python",
        "title": "Python 12：斐波那契数列",
        "description": (
            "fib(n) 应该返回第 n 个斐波那契数（fib(0)=0, fib(1)=1, fib(2)=1, ...）。"
            "当前 fib(1) 会发生无限递归，期望返回 1；fib(6) 应返回 8。"
        ),
        "buggy_code": (
            "def fib(n):\n"
            "    if n == 0:\n"
            "        return 0\n"
            "    return fib(n - 1) + fib(n - 2)\n"
            "\n"
            "print(fib(6))\n"
        ),
        "test_code": (
            "assert fib(0) == 0\n"
            "assert fib(1) == 1\n"
            "assert fib(6) == 8\n"
            "assert fib(10) == 55\n"
            "print('ALL_TESTS_PASSED')\n"
        ),
    },
    {
        "id": "py_word_count",
        "language": "python",
        "title": "Python 13：单词计数",
        "description": (
            "word_count(text) 应该统计每个单词出现的次数，返回字典。"
            "当前 word_count('a b a') 返回 {'a': 1, 'b': 1}，期望返回 {'a': 2, 'b': 1}。"
        ),
        "buggy_code": (
            "def word_count(text):\n"
            "    counts = {}\n"
            "    for word in text.split():\n"
            "        counts[word] = 1\n"
            "    return counts\n"
            "\n"
            "print(word_count('a b a'))\n"
        ),
        "test_code": (
            "assert word_count('a b a') == {'a': 2, 'b': 1}\n"
            "assert word_count('x x x') == {'x': 3}\n"
            "assert word_count('') == {}\n"
            "print('ALL_TESTS_PASSED')\n"
        ),
    },
    {
        "id": "py_leap_year",
        "language": "python",
        "title": "Python 14：闰年判断",
        "description": (
            "is_leap_year(year) 应该按公历规则判断闰年：能被 4 整除但不能被 100 整除，"
            "或者能被 400 整除。当前 is_leap_year(1900) 返回 True，期望返回 False。"
        ),
        "buggy_code": (
            "def is_leap_year(year):\n"
            "    return year % 4 == 0\n"
            "\n"
            "print(is_leap_year(1900))\n"
        ),
        "test_code": (
            "assert is_leap_year(2024) is True\n"
            "assert is_leap_year(1900) is False\n"
            "assert is_leap_year(2000) is True\n"
            "assert is_leap_year(2023) is False\n"
            "print('ALL_TESTS_PASSED')\n"
        ),
    },
    {
        "id": "py_flatten",
        "language": "python",
        "title": "Python 15：嵌套列表展平",
        "description": (
            "flatten(lst) 应该把任意层嵌套的列表展平成一维列表。"
            "当前 flatten([1, [2, [3, 4]], 5]) 返回 [1, 2, [3, 4], 5]，期望返回 [1, 2, 3, 4, 5]。"
        ),
        "buggy_code": (
            "def flatten(lst):\n"
            "    result = []\n"
            "    for x in lst:\n"
            "        if isinstance(x, list):\n"
            "            result.extend(x)\n"
            "        else:\n"
            "            result.append(x)\n"
            "    return result\n"
            "\n"
            "print(flatten([1, [2, [3, 4]], 5]))\n"
        ),
        "test_code": (
            "assert flatten([1, [2, [3, 4]], 5]) == [1, 2, 3, 4, 5]\n"
            "assert flatten([]) == []\n"
            "assert flatten([[[1]], [2, [3]]]) == [1, 2, 3]\n"
            "print('ALL_TESTS_PASSED')\n"
        ),
    },
    # ---------------- C++ 1-5（仅编译检查） ----------------
    {
        "id": "cpp_semicolon",
        "language": "cpp",
        "check_mode": "compile",
        "title": "C++ 1：缺少分号（编译检查）",
        "description": "add(a, b) 中的 return 语句缺少分号，导致编译失败。请修复它，使代码能通过编译。",
        "buggy_code": (
            "#include <iostream>\n"
            "\n"
            "int add(int a, int b) {\n"
            "    return a + b\n"
            "}\n"
        ),
        "test_code": "",
    },
    {
        "id": "cpp_typo",
        "language": "cpp",
        "check_mode": "compile",
        "title": "C++ 2：变量名拼写错误（编译检查）",
        "description": (
            "add(a, b) 把结果存进了 sum，但 return 写成了 smu，导致编译时报未声明标识符。"
            "请修复它，使代码能通过编译。"
        ),
        "buggy_code": (
            "#include <iostream>\n"
            "\n"
            "int add(int a, int b) {\n"
            "    int sum = a + b;\n"
            "    return smu;\n"
            "}\n"
        ),
        "test_code": "",
    },
    {
        "id": "cpp_brace",
        "language": "cpp",
        "check_mode": "compile",
        "title": "C++ 3：缺少右花括号（编译检查）",
        "description": "add(a, b) 函数体末尾缺少右花括号，导致编译报错。请修复它，使代码能通过编译。",
        "buggy_code": (
            "#include <iostream>\n"
            "\n"
            "int add(int a, int b) {\n"
            "    return a + b;\n"
            "\n"
        ),
        "test_code": "",
    },
    {
        "id": "cpp_no_return_type",
        "language": "cpp",
        "check_mode": "compile",
        "title": "C++ 4：void 函数却返回值（编译检查）",
        "description": (
            "add(a, b) 的返回类型写成了 void，但函数体里却 return 了 a + b，导致编译错误。"
            "请修复它，使代码能通过编译。"
        ),
        "buggy_code": (
            "#include <iostream>\n"
            "\n"
            "void add(int a, int b) {\n"
            "    return a + b;\n"
            "}\n"
        ),
        "test_code": "",
    },
    {
        "id": "cpp_type_mismatch",
        "language": "cpp",
        "check_mode": "compile",
        "title": "C++ 5：返回类型不匹配（编译检查）",
        "description": (
            "add(a, b) 的返回类型是 int，但 return 却返回了字符串字面量 'a + b'，导致编译错误。"
            "请修复它，使代码能通过编译。"
        ),
        "buggy_code": (
            "#include <iostream>\n"
            "\n"
            "int add(int a, int b) {\n"
            "    return \"a + b\";\n"
            "}\n"
        ),
        "test_code": "",
    },
]
